"""Attempt-event validation. The rules are in docs/integration-contract.md."""

from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.modules.planner.taxonomy import CRITERION_SKILLS, SUB_SKILLS, criteria_for

Band = Annotated[float, Field(ge=0, le=9, multiple_of=0.5)]
Identifier = Annotated[str, Field(min_length=1, max_length=64)]


class _Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class AttemptItem(_Strict):
    sub_skill: str
    correct: bool
    time_sec: Annotated[float, Field(ge=0)]
    difficulty: Annotated[float, Field(ge=0, le=1)]


class AttemptEvent(_Strict):
    user_id: Identifier
    session_id: Identifier
    skill: Literal["reading", "listening", "writing", "speaking"]
    module_type: Literal["academic", "general_training"]
    completed_at: AwareDatetime
    duration_sec: Annotated[int, Field(ge=0)]
    band: Band
    criteria: dict[str, Band] | None
    items: list[AttemptItem]
    error_tags: list[str]
    planned_task_id: Identifier | None

    @model_validator(mode="after")
    def _matches_skill(self) -> Self:
        if self.skill in CRITERION_SKILLS:
            expected = criteria_for(self.skill)
            if self.criteria is None or set(self.criteria) != expected:
                raise ValueError(
                    f"{self.skill} criteria must be exactly {sorted(expected)}"
                )
            if self.items:
                raise ValueError(f"{self.skill} items must be empty")
            return self

        if self.criteria is not None:
            raise ValueError(f"{self.skill} criteria must be null")
        if not self.items:
            raise ValueError(f"{self.skill} needs at least one item")
        for item in self.items:
            known = SUB_SKILLS.get(item.sub_skill)
            if known is None or known.skill != self.skill:
                raise ValueError(f"unknown {self.skill} sub_skill: {item.sub_skill}")
        return self


def parse_event(raw: str | bytes) -> AttemptEvent:
    """Validate a raw JSON body. Raises pydantic.ValidationError if invalid."""
    return AttemptEvent.model_validate_json(raw)
