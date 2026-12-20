"""Question format and request bodies for Reading and Listening."""

from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas import Identifier, ModuleType, Unit

MAX_QUESTIONS = 20
MAX_WORDS = 2


@dataclass(frozen=True)
class QuestionType:
    kind: Literal["choice", "tfng", "text"]
    instructions: str


_LIMIT = "Write NO MORE THAN TWO WORDS AND/OR A NUMBER for each answer."

READING_TYPES = {
    "mcq": QuestionType("choice", "Choose the correct letter, A, B, C or D."),
    "tfng": QuestionType(
        "tfng",
        "Do the following statements agree with the information in the passage? "
        "Choose TRUE, FALSE or NOT GIVEN.",
    ),
    "matching_headings": QuestionType(
        "choice", "Choose the correct heading for each paragraph from the list."
    ),
    "sentence_completion": QuestionType(
        "text", f"Complete the sentences with words from the passage. {_LIMIT}"
    ),
    "short_answer": QuestionType(
        "text", f"Answer the questions with words from the passage. {_LIMIT}"
    ),
}
LISTENING_TYPES = {
    "form_completion": QuestionType("text", f"Complete the form. {_LIMIT}"),
    "note_completion": QuestionType("text", f"Complete the notes. {_LIMIT}"),
    "table_completion": QuestionType("text", f"Complete the table. {_LIMIT}"),
}
TYPES = {"reading": READING_TYPES, "listening": LISTENING_TYPES}


class Option(BaseModel):
    key: str
    text: str


class QuestionDraft(BaseModel):
    """What the LLM writes for one question."""

    question: Annotated[str, Field(min_length=1)]
    options: list[Option] | None = None
    answer_key: Annotated[str, Field(min_length=1)]
    accepted_variants: list[str] = []
    evidence_sentence: Annotated[str, Field(min_length=1)]
    difficulty: Unit
    # Table completion only: where the gap is.
    row: str | None = None
    column: str | None = None


class Question(QuestionDraft):
    id: str
    type: str
    sub_skill: str
    max_words: int | None = None

    def public(self) -> dict[str, Any]:
        """What the student may see before submitting."""
        hidden = {"answer_key", "accepted_variants", "evidence_sentence", "difficulty"}
        return self.model_dump(exclude=hidden, exclude_none=True)


class GenerateSettings(BaseModel):
    """Body of /generate, from the planner or from a student. Unknown fields are
    ignored, as the contract allows."""

    model_config = ConfigDict(extra="ignore")

    sub_skill: str | None = None
    question_types: list[str] = []
    question_count: Annotated[int, Field(ge=1)] | None = None
    difficulty: Unit = 0.5
    topic: Annotated[str, Field(min_length=1, max_length=80)] = "science"
    module_type: ModuleType = "academic"
    timed: bool = False
    planned_task_id: Identifier | None = None
    section: Annotated[int, Field(ge=1, le=4)] | None = None  # Listening only
    audio_seconds: Annotated[int, Field(ge=30, le=360)] | None = None  # Listening only


class SubmitRequest(BaseModel):
    """Body of /submit. Answers and times are keyed by question id."""

    model_config = ConfigDict(extra="ignore")

    content_id: Identifier
    session_id: Identifier
    answers: dict[str, Annotated[str, Field(max_length=200)]]
    time_sec: dict[str, Annotated[float, Field(ge=0, le=14400)]] = {}
    duration_sec: Annotated[int, Field(ge=0, le=14400)]
    planned_task_id: Identifier | None = None
