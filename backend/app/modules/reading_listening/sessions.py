"""Save content, score a submitted session and send its attempt event."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from flask import current_app
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User
from app.models.content import ContentItem
from app.schemas import AttemptEvent, AttemptItem

from .bands import FULL_TEST, band_for, scaled_score
from .models import PracticeSession
from .schemas import TYPES, GenerateSettings, Question, SubmitRequest
from .scoring import Marked, mark

log = logging.getLogger(__name__)
# Exam pace, the same as the planner's seconds_per_question.
PACE_SEC = {"reading": 90, "listening": 45}
NOTE = "Practice estimate, not an official IELTS result."


class RequestError(Exception):
    """The request cannot be carried out. Becomes an error response."""

    def __init__(self, message: str, status: int) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


@dataclass
class Content:
    """Generated content, before it is saved."""

    type: str
    public: dict[str, Any]  # shown to the student
    private: dict[str, Any]  # revealed after submitting
    questions: list[Question]
    stats: dict[str, int] = field(default_factory=dict)


# --- content ---


def require_user(user_id: str) -> None:
    if db.session.get(User, user_id) is None:
        raise RequestError("unknown user", 404)


def save_content(
    skill: str, user_id: str, settings: GenerateSettings, content: Content
) -> ContentItem:
    questions = content.questions
    used_types = list(dict.fromkeys(q.type for q in questions))
    item = ContentItem(
        user_id=user_id,
        skill=skill,
        type=content.type,
        module_type=settings.module_type,
        payload={
            **content.public,
            "questions": [q.public() for q in questions],
            "instructions": {t: TYPES[skill][t].instructions for t in used_types},
            "time_limit_sec": len(questions) * PACE_SEC[skill] if settings.timed else None,
        },
        answer_key={
            **content.private,
            "questions": [q.model_dump() for q in questions],
            "validation": content.stats,
        },
        difficulty=sum(q.difficulty for q in questions) / len(questions),
        sub_skills=list(dict.fromkeys(q.sub_skill for q in questions)),
        planned_task_id=settings.planned_task_id,
    )
    db.session.add(item)
    db.session.commit()
    return item


def content_json(item: ContentItem) -> dict[str, Any]:
    """The reply of /generate and GET /content: no answers in it. The session id is
    new each time; the client sends it back with /submit and reuses it to retry."""
    return {
        "content_id": item.id,
        "session_id": f"s_{uuid4().hex}",
        "skill": item.skill,
        "module_type": item.module_type,
        "planned_task_id": item.planned_task_id,
        **item.payload,
    }


def load_content(skill: str, user_id: str, content_id: str) -> ContentItem:
    item = db.session.get(ContentItem, content_id)
    if item is None or item.user_id != user_id or item.skill != skill:
        raise RequestError("content not found", 404)
    return item


# --- scoring a session ---


def _times(questions: Sequence[Question], body: SubmitRequest) -> list[float]:
    """Seconds per question. Without any timing, share the duration equally."""
    if not body.time_sec:
        return [round(body.duration_sec / len(questions), 1)] * len(questions)
    return [body.time_sec.get(q.id, 0.0) for q in questions]


def _by_type(
    questions: Sequence[Question], marks: Sequence[Marked], times: Sequence[float]
) -> dict[str, dict[str, float]]:
    totals: dict[str, dict[str, float]] = {}
    for q, marked, seconds in zip(questions, marks, times, strict=True):
        row = totals.setdefault(q.type, {"correct": 0, "total": 0, "time_sec": 0.0})
        row["correct"] += marked.correct
        row["total"] += 1
        row["time_sec"] += seconds
    for row in totals.values():
        row["avg_time_sec"] = round(row.pop("time_sec") / row["total"], 1)
    return totals


def score(
    item: ContentItem, user_id: str, body: SubmitRequest
) -> tuple[AttemptEvent, dict[str, Any]]:
    """Mark every question. Returns the attempt event and the result to show."""
    questions = [Question.model_validate(q) for q in item.answer_key["questions"]]
    unknown = (set(body.answers) | set(body.time_sec)) - {q.id for q in questions}
    if unknown:
        raise RequestError(f"unknown question ids: {sorted(unknown)}", 400)

    marks = [mark(q, body.answers.get(q.id)) for q in questions]
    times = _times(questions, body)
    correct = sum(m.correct for m in marks)
    raw = scaled_score(correct, len(questions))
    # Local time, so a late session counts for the right day.
    timezone = ZoneInfo(db.session.get(User, user_id).timezone)
    event = AttemptEvent(
        user_id=user_id,
        session_id=body.session_id,
        skill=item.skill,
        module_type=item.module_type,
        completed_at=datetime.now(timezone),
        duration_sec=body.duration_sec,
        band=band_for(item.skill, item.module_type, raw),
        criteria=None,
        items=[
            AttemptItem(
                sub_skill=q.sub_skill,
                correct=m.correct,
                time_sec=seconds,
                difficulty=q.difficulty,
            )
            for q, m, seconds in zip(questions, marks, times, strict=True)
        ],
        error_tags=sorted({m.error_tag for m in marks if m.error_tag}),
        planned_task_id=body.planned_task_id or item.planned_task_id,
    )
    timestamps = item.answer_key.get("timestamps", {})
    result = {
        "session_id": body.session_id,
        "content_id": item.id,
        "band": event.band,
        "band_is_estimate": len(questions) < FULL_TEST,
        "note": NOTE,
        "correct": correct,
        "total": len(questions),
        "scaled_score": raw,
        "by_type": _by_type(questions, marks, times),
        "error_tags": event.error_tags,
        "transcript": item.answer_key.get("transcript"),
        "questions": [
            {
                **q.public(),
                "your_answer": body.answers.get(q.id, ""),
                "correct": m.correct,
                "correct_answer": q.answer_key,
                "evidence_sentence": q.evidence_sentence,
                "error_tag": m.error_tag,
                "time_sec": seconds,
                **timestamps.get(q.id, {}),
            }
            for q, m, seconds in zip(questions, marks, times, strict=True)
        ],
    }
    return event, result


def submit(skill: str, user_id: str, body: SubmitRequest) -> dict[str, Any]:
    """Score a session, save it and send its event. Retrying with the same
    session_id returns the saved result and never creates a second attempt."""
    item = load_content(skill, user_id, body.content_id)
    saved = db.session.scalar(select(PracticeSession).filter_by(content_id=item.id))
    if saved is None:
        event, result = score(item, user_id, body)
        saved = PracticeSession(
            session_id=body.session_id,
            user_id=user_id,
            content_id=item.id,
            event=event.model_dump(mode="json"),
            result=result,
        )
        db.session.add(saved)
        try:
            db.session.commit()
        except IntegrityError:  # submitted twice at once, or the id is taken
            db.session.rollback()
            raise RequestError("this session was already submitted", 409) from None
    elif saved.session_id != body.session_id:
        raise RequestError("this content was already submitted", 409)

    result = dict(saved.result)
    send_pending(user_id)
    status = db.session.get(PracticeSession, body.session_id).planner_status
    return {**result, "planner": {"status": status}}


# --- attempt events ---


def _send(event: dict[str, Any]) -> str:
    """Post one event to the planner. Returns the new planner_status."""
    try:
        response = current_app.test_client().post("/api/planner/events", json=event)
    except Exception:  # in debug and tests a crash in the planner reaches us
        log.exception("The planner failed on session %s", event["session_id"])
        db.session.rollback()
        return "pending"
    if response.status_code < 300:
        return "accepted"
    db.session.rollback()
    if response.status_code == 400:
        log.error("The planner rejected %s: %s", event["session_id"], response.get_data(True))
        return "rejected"
    log.warning("The planner answered %s; will send again", response.status_code)
    return "pending"


def send_pending(user_id: str | None = None) -> int:
    """Send saved events the planner has not accepted yet, oldest first. Resending
    is safe: the planner ignores a session_id it already has. Returns how many
    are still waiting."""
    query = select(PracticeSession.session_id).filter_by(planner_status="pending")
    if user_id is not None:
        query = query.filter_by(user_id=user_id)
    ids = db.session.scalars(query.order_by(PracticeSession.created_at)).all()
    waiting = 0
    for session_id in ids:
        status = _send(db.session.get(PracticeSession, session_id).event)
        db.session.get(PracticeSession, session_id).planner_status = status
        db.session.commit()
        waiting += status == "pending"
    return waiting
