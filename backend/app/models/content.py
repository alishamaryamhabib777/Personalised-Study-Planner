"""content_items — generated content, shared by M1, M2 and M3.

Import it directly: `from app.models.content import ContentItem`.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from . import Base


class ContentItem(Base):
    __tablename__ = "content_items"
    __table_args__ = (
        CheckConstraint(
            "skill IN ('reading', 'listening', 'writing', 'speaking')", name="skill_valid"
        ),
        CheckConstraint("difficulty BETWEEN 0 AND 1", name="difficulty_range"),
    )

    id: Mapped[str] = mapped_column(
        String(64), primary_key=True, default=lambda: f"c_{uuid4().hex}"
    )
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    skill: Mapped[str] = mapped_column(String(64))
    # What it is within the skill, e.g. "passage" or "section_1".
    type: Mapped[str] = mapped_column(String(64))
    module_type: Mapped[str] = mapped_column(String(64), default="academic")
    # What the student may see before submitting. Never put answers here.
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    answer_key: Mapped[dict[str, Any]] = mapped_column(JSON)
    difficulty: Mapped[float] = mapped_column(Float)
    sub_skills: Mapped[list[str]] = mapped_column(JSON)
    # The plan task it was made for. No foreign key: plan_tasks belongs to M4.
    planned_task_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
