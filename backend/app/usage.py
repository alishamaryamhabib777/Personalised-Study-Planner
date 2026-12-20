"""Keeps Google speech services inside their free monthly allowance.

Reserve the cost before calling Google, and do not call it when reserve() says no.
If the count cannot be read or saved the answer is also no, so a fault never costs
money. A failed call stays counted, because Google may still have billed it.
"""

import logging
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models.usage import ServiceUsage

log = logging.getLogger(__name__)
GOOGLE_BILLING_ZONE = ZoneInfo("America/Los_Angeles")  # Google's months start here


class UsageLimitReached(Exception):
    """This call could go over the free allowance, so it was not made."""


@dataclass(frozen=True)
class Allowance:
    free: int  # what Google gives each month
    limit: int  # where we stop


# https://cloud.google.com/text-to-speech/pricing and /speech-to-text/pricing (December 2026)
ALLOWANCES = {
    "tts": Allowance(free=4_000_000, limit=3_600_000),  # characters, WaveNet voices
    "stt": Allowance(free=60 * 60, limit=54 * 60),  # seconds, V1 API
}


@dataclass(frozen=True)
class Reservation:
    service: str
    month: str
    amount: int


def _today() -> date:
    return datetime.now(GOOGLE_BILLING_ZONE).date()


def current_month() -> str:
    return _today().strftime("%Y-%m")


def resets_on() -> date:
    today = _today()
    return date(today.year + today.month // 12, today.month % 12 + 1, 1)


def used(service: str) -> int:
    row = db.session.get(ServiceUsage, (service, current_month()), populate_existing=True)
    return row.used if row else 0


def reserve(service: str, amount: int) -> Reservation:
    """Count `amount` now, or raise UsageLimitReached and count nothing."""
    month = current_month()
    try:
        _ensure_row(service, month)
        # One statement, so two requests at once cannot both take the last of it.
        counted = db.session.execute(
            update(ServiceUsage)
            .where(
                ServiceUsage.service == service,
                ServiceUsage.month == month,
                ServiceUsage.used + amount <= ALLOWANCES[service].limit,
            )
            .values(used=ServiceUsage.used + amount)
            .execution_options(synchronize_session=False)
        ).rowcount
        db.session.commit()
    except Exception as error:
        db.session.rollback()
        log.exception("Could not count %s usage; the call is not made", service)
        raise UsageLimitReached(service) from error
    if counted != 1:
        log.warning("The free monthly %s allowance is used up", service)
        raise UsageLimitReached(service)
    return Reservation(service, month, amount)


def settle(reservation: Reservation, actual: int) -> None:
    """Replace the reserved amount with what was really used."""
    db.session.execute(
        update(ServiceUsage)
        .where(ServiceUsage.service == reservation.service, ServiceUsage.month == reservation.month)
        .values(used=ServiceUsage.used - reservation.amount + actual)
        .execution_options(synchronize_session=False)
    )
    db.session.commit()


def _ensure_row(service: str, month: str) -> None:
    if db.session.get(ServiceUsage, (service, month)) is None:
        db.session.add(ServiceUsage(service=service, month=month, used=0))
        try:
            db.session.commit()
        except IntegrityError:  # another request added it first
            db.session.rollback()
