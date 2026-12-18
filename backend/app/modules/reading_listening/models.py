"""practice_sessions — M1's record of submitted Reading and Listening sessions.

It holds the attempt event until the planner has accepted it, so an event is
not lost if the planner is down and never sent as two different sessions.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


class PracticeSession(Base):
    __tablename__ = "practice_sessions"
    __table_args__ = (
        CheckConstraint(
            "planner_status IN ('pending', 'accepted', 'rejected')", name="planner_status_valid"
        ),
    )

    session_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    # Unique: the answers are shown after submitting, so a set counts only once.
    content_id: Mapped[str] = mapped_column(String(64), ForeignKey("content_items.id"), unique=True)
    event: Mapped[dict[str, Any]] = mapped_column(JSON)
    result: Mapped[dict[str, Any]] = mapped_column(JSON)
    planner_status: Mapped[str] = mapped_column(String(64), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
