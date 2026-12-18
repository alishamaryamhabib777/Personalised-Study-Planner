"""Builders for planner tests."""

from datetime import UTC, date, datetime, time
from itertools import count
from typing import Any

from app.modules.planner.diagnosis import Goal
from app.modules.planner.events import AttemptEvent

MONDAY = date(2027, 2, 8)
_numbers = count()


def goal(**changes: Any) -> Goal:
    values = {
        "target_overall": 7.0,
        "exam_date": date(2027, 3, 15),
        "minutes_per_day": 90,
    }
    return Goal(**(values | changes))


def answers(sub_skill: str, results: str, **changes: Any) -> list[dict[str, Any]]:
    """answers("reading.tfng", "110") is two right answers, then one wrong."""
    base = {"sub_skill": sub_skill, "time_sec": 30.0, "difficulty": 0.7}
    return [base | {"correct": r == "1"} | changes for r in results]


def attempt(
    skill: str, band: float, day: date = MONDAY, **changes: Any
) -> AttemptEvent:
    codes = {
        "writing": ("tr", "cc", "lr", "gra"),
        "speaking": ("fc", "lr", "gra", "pr"),
    }
    first_type = {"reading": "reading.tfng", "listening": "listening.note_completion"}
    values: dict[str, Any] = {
        "user_id": "u_1",
        "session_id": f"s_{next(_numbers)}",
        "skill": skill,
        "module_type": "academic",
        "completed_at": datetime.combine(day, time(12), UTC),
        "duration_sec": 600,
        "band": band,
        "criteria": dict.fromkeys(codes[skill], band) if skill in codes else None,
        "items": [] if skill in codes else answers(first_type[skill], "10"),
        "error_tags": [],
        "planned_task_id": None,
    }
    return AttemptEvent.model_validate(values | changes)
