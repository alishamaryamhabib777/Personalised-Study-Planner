from collections.abc import Iterator
from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Any

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models
from app.modules.planner.taxonomy import SUB_SKILLS


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    # SQLite ignores foreign keys unless asked.
    event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    models.Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(models.User(id="u_1", email="ali@example.com", name="Ali"))
        db.add_all(models.SubSkill(**asdict(s)) for s in SUB_SKILLS.values())
        db.commit()
        yield db
    engine.dispose()


def attempt(**changes: Any) -> models.Attempt:
    values = {
        "session_id": "s_1",
        "user_id": "u_1",
        "skill": "reading",
        "module_type": "academic",
        "completed_at": datetime(2027, 2, 10, tzinfo=UTC),
        "duration_sec": 60,
        "band": 6.5,
    }
    return models.Attempt(**(values | changes))


def goal(**changes: Any) -> models.LearnerGoal:
    values = {
        "user_id": "u_1",
        "module_type": "academic",
        "target_overall": 7.0,
        "exam_date": date(2027, 3, 15),
        "minutes_per_day": 90,
        "days_off": [6],
    }
    return models.LearnerGoal(**(values | changes))


def test_one_row_in_every_table(session: Session) -> None:
    session.add_all([goal(), models.StudyPlan(id="p_1", user_id="u_1")])
    session.flush()
    session.add(
        models.PlanTask(
            id="t_1",
            plan_id="p_1",
            date=date(2027, 2, 10),
            task_type="drill",
            skill="reading",
            sub_skill_id="reading.tfng",
            minutes=15,
            settings={"question_count": 8, "topic": "science"},
            reason="You missed 4 of 6 True/False/Not Given questions.",
        )
    )
    session.flush()
    session.add(attempt(planned_task_id="t_1"))
    session.flush()
    session.add(
        models.AttemptItem(
            session_id="s_1",
            position=0,
            sub_skill_id="reading.tfng",
            correct=False,
            time_sec=95,
            difficulty=0.6,
        )
    )
    session.add(models.Mastery(user_id="u_1", sub_skill_id="reading.tfng", mastery=0.35))
    session.commit()
    # Only the core tables: the skill modules add their own to the same metadata.
    for name in set(models.__all__) - {"Base"}:
        assert session.scalars(select(getattr(models, name))).first() is not None, name


def test_same_session_cannot_be_stored_twice(session: Session) -> None:
    session.add(attempt())
    session.commit()
    session.expunge_all()
    session.add(attempt())
    with pytest.raises(IntegrityError, match="UNIQUE"):
        session.commit()


@pytest.mark.parametrize(
    ("row", "constraint"),
    [
        (goal(minutes_per_day=10), "minutes_per_day_range"),
        (goal(target_overall=3.5), "target_overall_range"),
        (attempt(band=9.5), "band_range"),
        (attempt(skill="grammar"), "skill_valid"),
        (attempt(user_id="nobody"), "FOREIGN KEY"),
    ],
)
def test_bad_rows_are_refused(session: Session, row: models.Base, constraint: str) -> None:
    session.add(row)
    with pytest.raises(IntegrityError, match=constraint):
        session.commit()
