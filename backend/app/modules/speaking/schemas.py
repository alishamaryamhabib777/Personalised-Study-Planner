from typing import Literal

from pydantic import BaseModel, Field, model_validator


class WordIn(BaseModel):
    word: str
    start: float | None = None
    end: float | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)


class GenerateRequest(BaseModel):
    """What is saved with the session. Other settings go to bank.build_session."""

    module_type: Literal["academic", "general_training"] = "academic"
    difficulty: float = Field(default=0.5, ge=0, le=1)
    planned_task_id: str | None = Field(default=None, max_length=64)


class SubmitRequest(BaseModel):
    session_id: str
    module_type: Literal["academic", "general_training"] = "academic"
    duration_sec: int | None = Field(default=None, ge=0)
    words: list[WordIn] = []
    transcript: str | None = None
    planned_task_id: str | None = None
    question: str | None = None  # Part 2 cue-card topic; used for the band-8 model answer

    @model_validator(mode="after")
    def need_words_or_transcript(self) -> "SubmitRequest":
        if not self.words and not (self.transcript and self.transcript.strip()):
            raise ValueError("provide 'words' (with timestamps) or a 'transcript'")
        return self
