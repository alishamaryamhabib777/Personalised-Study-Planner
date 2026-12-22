from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    user_id: str | None = None
    planned_task_id: str | None = Field(default=None, max_length=64)
    module_type: Literal["academic", "general_training"] = "academic"
    task: Literal[1, 2] = 2
    task_type: Literal["task_1", "task_2", "practice", "drill", "review", "diagnostic"] | None = (
        None
    )
    chart: Literal["line", "bar", "pie"] = "line"
    essay_type: Literal[
        "opinion",
        "discussion",
        "problem_solution",
        "advantages_disadvantages",
        "two_part",
    ] = "opinion"
    topic: str | None = None
    difficulty: float = Field(default=0.5, ge=0, le=1)
    seed: int | None = None  # None: a new chart each time

    @model_validator(mode="after")
    def derive_task(self) -> "GenerateRequest":
        if self.task_type in {"task_1", "diagnostic"} and self.task == 2:
            self.task = 1
        elif self.task_type == "task_2" and self.task == 2:
            self.task = 2
        return self


class SubmitRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str
    module_type: Literal["academic", "general_training"] = "academic"
    essay: str | None = None
    text: str | None = None
    transcript: str | None = None
    content_id: str | None = None
    duration_sec: int = Field(default=0, ge=0)
    planned_task_id: str | None = None
    previous_essay: str | None = None
    previous_criteria: dict[str, float] | None = None

    @model_validator(mode="after")
    def have_essay(self) -> "SubmitRequest":
        value = self.essay or self.text or self.transcript
        if not value or not value.strip():
            raise ValueError("provide 'essay' (or 'text')")
        self.essay = value.strip()
        return self
