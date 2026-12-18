"""SQLAlchemy definitions of the core tables. See docs/data-model.md."""

from datetime import date, datetime
from typing import Any, ClassVar

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    # Fixed constraint names keep migrations predictable.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map: ClassVar[dict[Any, Any]] = {
        str: String(64),
        datetime: DateTime(timezone=True),
        dict[str, Any]: JSON(none_as_null=True),
        list[str]: JSON,
        list[int]: JSON,
    }


def _one_of(column: str, *values: str) -> CheckConstraint:
    allowed = ", ".join(f"'{v}'" for v in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=f"{column}_valid")


def _between(column: str, low: float, high: float) -> CheckConstraint:
    return CheckConstraint(f"{column} BETWEEN {low} AND {high}", name=f"{column}_range")


def _skill() -> CheckConstraint:
    return _one_of("skill", "reading", "listening", "writing", "speaking")


def _module_type() -> CheckConstraint:
    return _one_of("module_type", "academic", "general_training")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (_one_of("role", "student", "admin"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(default="student")
    timezone: Mapped[str] = mapped_column(default="UTC")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class LearnerGoal(Base):
    __tablename__ = "learner_goals"
    __table_args__ = (
        _module_type(),
        _between("target_overall", 4, 9),
        _between("target_reading", 0, 9),
        _between("target_listening", 0, 9),
        _between("target_writing", 0, 9),
        _between("target_speaking", 0, 9),
        _between("minutes_per_day", 15, 240),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    module_type: Mapped[str]
    target_overall: Mapped[float]
    target_reading: Mapped[float | None]
    target_listening: Mapped[float | None]
    target_writing: Mapped[float | None]
    target_speaking: Mapped[float | None]
    exam_date: Mapped[date]
    minutes_per_day: Mapped[int]
    days_off: Mapped[list[int]] = mapped_column(default=list)
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )


class SubSkill(Base):
    __tablename__ = "sub_skills"
    __table_args__ = (_skill(), _between("weight", 0, 1))

    id: Mapped[str] = mapped_column(primary_key=True)
    skill: Mapped[str]
    name: Mapped[str] = mapped_column(String(120))
    weight: Mapped[float]


class StudyPlan(Base):
    __tablename__ = "study_plan"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), unique=True)
    # Local date of the last overnight run, so each student gets one per day.
    last_nightly_on: Mapped[date | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )


class PlanTask(Base):
    __tablename__ = "plan_tasks"
    __table_args__ = (
        _skill(),
        _one_of("task_type", "diagnostic", "practice", "drill", "review", "mock"),
        _one_of("status", "pending", "done", "missed", "dropped"),
        CheckConstraint("minutes > 0", name="minutes_positive"),
        Index(None, "plan_id", "date"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    plan_id: Mapped[str] = mapped_column(ForeignKey("study_plan.id"))
    date: Mapped[date]
    task_type: Mapped[str]
    skill: Mapped[str | None]
    sub_skill_id: Mapped[str | None] = mapped_column(ForeignKey("sub_skills.id"))
    minutes: Mapped[int]
    priority: Mapped[float] = mapped_column(default=0.0)
    settings: Mapped[dict[str, Any]] = mapped_column(default=dict)
    content_item_id: Mapped[str | None]
    moved_from: Mapped[date | None]
    status: Mapped[str] = mapped_column(default="pending")
    reason: Mapped[str] = mapped_column(Text)


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (
        _skill(),
        _module_type(),
        _between("band", 0, 9),
        CheckConstraint("duration_sec >= 0", name="duration_sec_positive"),
        Index(None, "user_id", "completed_at"),
    )

    # The primary key stops the same session being counted twice.
    session_id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    skill: Mapped[str]
    module_type: Mapped[str]
    completed_at: Mapped[datetime]
    received_at: Mapped[datetime] = mapped_column(server_default=func.now())
    duration_sec: Mapped[int]
    band: Mapped[float]
    criteria: Mapped[dict[str, Any] | None]
    error_tags: Mapped[list[str]] = mapped_column(default=list)
    planned_task_id: Mapped[str | None] = mapped_column(ForeignKey("plan_tasks.id"))


class AttemptItem(Base):
    __tablename__ = "attempt_items"
    __table_args__ = (
        _between("difficulty", 0, 1),
        CheckConstraint("time_sec >= 0", name="time_sec_positive"),
    )

    session_id: Mapped[str] = mapped_column(
        ForeignKey("attempts.session_id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    sub_skill_id: Mapped[str] = mapped_column(ForeignKey("sub_skills.id"))
    correct: Mapped[bool]
    time_sec: Mapped[float]
    difficulty: Mapped[float]


class Mastery(Base):
    __tablename__ = "mastery"
    __table_args__ = (_between("mastery", 0, 1), _between("band_estimate", 0, 9))

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    sub_skill_id: Mapped[str] = mapped_column(
        ForeignKey("sub_skills.id"), primary_key=True
    )
    mastery: Mapped[float]
    band_estimate: Mapped[float | None]
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )
