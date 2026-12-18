"""Schemas shared by the skill modules. The rules are in docs/integration-contract.md."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

Band = Annotated[float, Field(ge=0, le=9, multiple_of=0.5)]
Unit = Annotated[float, Field(ge=0, le=1)]
Identifier = Annotated[str, Field(min_length=1, max_length=64)]
ModuleType = Literal["academic", "general_training"]


class AttemptItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sub_skill: str
    correct: bool
    time_sec: Annotated[float, Field(ge=0)]
    difficulty: Unit


class AttemptEvent(BaseModel):
    """One finished session. Send `event.model_dump(mode="json")` to the planner."""

    model_config = ConfigDict(extra="forbid")

    user_id: Identifier
    session_id: Identifier
    skill: Literal["reading", "listening", "writing", "speaking"]
    module_type: ModuleType
    completed_at: AwareDatetime
    duration_sec: Annotated[int, Field(ge=0)]
    band: Band
    criteria: dict[str, Band] | None
    items: list[AttemptItem]
    error_tags: list[str]
    planned_task_id: Identifier | None
