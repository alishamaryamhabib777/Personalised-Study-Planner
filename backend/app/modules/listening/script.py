"""The script format, and how to find a sentence in it."""

from collections.abc import Sequence
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, model_validator

from ..reading_listening.chain import squash


class Speaker(BaseModel):
    name: str
    gender: Literal["female", "male"]
    accent: Literal["british", "australian", "north_american"]


class Turn(BaseModel):
    speaker: str
    text: Annotated[str, Field(min_length=1, max_length=2000)]


class Script(BaseModel):
    title: str
    speakers: Annotated[list[Speaker], Field(min_length=1, max_length=4)]
    turns: Annotated[list[Turn], Field(min_length=1)]

    @model_validator(mode="after")
    def _known_speakers(self) -> Self:
        unknown = {t.speaker for t in self.turns} - {s.name for s in self.speakers}
        if unknown:
            raise ValueError(f"turns by unknown speakers: {sorted(unknown)}")
        return self

    def word_count(self) -> int:
        return sum(len(t.text.split()) for t in self.turns)

    def source(self) -> str:
        return "\n".join(f"{t.speaker}: {t.text}" for t in self.turns)


def find_turn(turns: Sequence[Turn], sentence: str) -> int | None:
    """Index of the turn that contains the sentence."""
    wanted = squash(sentence)
    return next((i for i, t in enumerate(turns) if wanted in squash(t.text)), None)
