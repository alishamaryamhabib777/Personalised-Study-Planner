"""Core tables. The design is explained in docs/data-model.md."""

from app.models.core import (
    Attempt,
    AttemptItem,
    Base,
    LearnerGoal,
    Mastery,
    PlanTask,
    StudyPlan,
    SubSkill,
    User,
)

__all__ = [
    "Attempt",
    "AttemptItem",
    "Base",
    "LearnerGoal",
    "Mastery",
    "PlanTask",
    "StudyPlan",
    "SubSkill",
    "User",
]
