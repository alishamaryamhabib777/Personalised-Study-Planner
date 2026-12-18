"""LLM steps shared by Reading and Listening: ask for JSON, write questions, and
have a validator agent re-answer them from the source text alone."""

import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from string import Template
from typing import Any

from pydantic import BaseModel, ValidationError

from app.llm import ChatModel

from .schemas import MAX_WORDS, TYPES, Question, QuestionDraft
from .scoring import mark, normalise, question_kind, tfng, within_limit

log = logging.getLogger(__name__)
PROMPTS = Path(__file__).parent / "prompts"
ROUNDS = 3
GAP = "______"


class GenerationError(Exception):
    """The content could not be generated."""


def load_prompt(path: Path, **values: Any) -> str:
    return Template(path.read_text(encoding="utf-8")).substitute(values)


def _text(reply: Any) -> str:
    content = getattr(reply, "content", reply)
    if isinstance(content, list):  # some providers return a list of blocks
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    return str(content)


def ask[M: BaseModel](llm: ChatModel, prompt: str, model: type[M]) -> M:
    """Ask for JSON and validate it. One more try if the reply is malformed."""
    request = prompt
    for _ in range(2):
        try:
            text = _text(llm.invoke(request))
        except Exception as error:  # any provider or network failure
            log.exception("The LLM call failed")
            raise GenerationError("the LLM call failed") from error
        try:
            return model.model_validate_json(text[text.index("{") : text.rindex("}") + 1])
        except (ValueError, ValidationError) as error:
            log.warning("Malformed LLM reply for %s: %s", model.__name__, error)
            request = f"{prompt}\n\nYour last reply was not valid: {error}\nReply with only JSON."
    raise GenerationError("the LLM did not return valid JSON")


class _Drafts(BaseModel):
    questions: list[QuestionDraft]


class _ValidatorAnswer(BaseModel):
    id: str
    answer: str


class _ValidatorAnswers(BaseModel):
    answers: list[_ValidatorAnswer]


@dataclass
class Built:
    questions: list[Question] = field(default_factory=list)
    generated: int = 0  # every draft, including rejected ones
    rejected: int = 0

    @property
    def stats(self) -> dict[str, int]:
        """For the report: the share of questions that pass validation."""
        return {"generated": self.generated, "rejected": self.rejected}


def squash(text: str) -> str:
    """Ignore case, spacing and quote style when comparing sentences."""
    return " ".join(text.replace("’", "'").replace("“", '"').replace("”", '"').split()).casefold()


def find_problem(question: Question, source: str) -> str | None:
    """Rule checks that need no LLM. None means the question is well formed."""
    if squash(question.evidence_sentence) not in squash(source):
        return "the evidence sentence is not in the text"
    kind = question_kind(question)
    if kind == "tfng":
        return None if tfng(question.answer_key) else "the key is not TRUE, FALSE or NOT GIVEN"
    if kind == "choice":
        keys = [o.key for o in question.options or []]
        if len(keys) < 3 or len(set(keys)) != len(keys):
            return "needs at least three options with different keys"
        return None if question.answer_key in keys else "the key is not one of the options"
    if not within_limit(question.answer_key, MAX_WORDS):
        return "the key breaks the word limit"
    if f" {normalise(question.answer_key)} " not in f" {normalise(source)} ":
        return "the key is not in the text"
    if question.type != "short_answer" and GAP not in question.question:
        return f"the question has no {GAP} gap"
    if question.type == "table_completion" and not (question.row and question.column):
        return "a table question needs a row and a column"
    return None


def validate(llm: ChatModel, questions: Sequence[Question], source: str) -> set[str]:
    """The validator agent. Returns the ids it answered the same way as the key."""
    if not questions:
        return set()
    shown = [
        q.public() | {"instructions": TYPES[q.sub_skill.split(".")[0]][q.type].instructions}
        for q in questions
    ]
    prompt = load_prompt(
        PROMPTS / "validator.md", source=source, questions=json.dumps(shown, ensure_ascii=False)
    )
    answers = {a.id: a.answer for a in ask(llm, prompt, _ValidatorAnswers).answers}
    return {q.id for q in questions if mark(q, answers.get(q.id)).correct}


def build_questions(
    llm: ChatModel,
    skill: str,
    source: str,
    counts: dict[str, int],
    difficulty: float,
    rules: dict[str, str],
) -> Built:
    """Write `counts` questions of each type, replacing the ones that are rejected.

    Returns fewer if some still fail after a few rounds, but at least half.
    """
    built = Built()
    for type_name, count in counts.items():
        kept: list[Question] = []
        for round_number in range(ROUNDS):
            missing = count - len(kept)
            if missing <= 0:
                break
            prompt = load_prompt(
                PROMPTS / "questions.md",
                source=source,
                count=missing,
                type=type_name.replace("_", " "),
                rules=rules[type_name],
                difficulty=difficulty,
                existing="\n".join(f"- {q.question}" for q in kept) or "(none)",
            )
            drafts = [
                Question(
                    **draft.model_dump(),
                    id=f"{type_name}-{round_number}-{i}",
                    type=type_name,
                    sub_skill=f"{skill}.{type_name}",
                    max_words=MAX_WORDS if TYPES[skill][type_name].kind == "text" else None,
                )
                for i, draft in enumerate(ask(llm, prompt, _Drafts).questions[:missing])
            ]
            seen = {squash(q.question) for q in kept}
            well_formed = []
            for q in drafts:
                problem = find_problem(q, source)
                if problem is None and squash(q.question) in seen:
                    problem = "the question repeats another one"
                if problem is None:
                    seen.add(squash(q.question))
                    well_formed.append(q)
                else:
                    log.info("Rejected %s question: %s", q.sub_skill, problem)
            agreed = validate(llm, well_formed, source)
            passed = [q for q in well_formed if q.id in agreed]
            built.generated += len(drafts)
            built.rejected += len(drafts) - len(passed)
            kept += passed
        built.questions += kept

    if len(built.questions) * 2 < sum(counts.values()):
        raise GenerationError("too many questions failed validation")
    number(built.questions)
    return built


def number(questions: Sequence[Question]) -> None:
    for i, question in enumerate(questions, start=1):
        question.id = f"q{i}"


def split_count(total: int, types: Sequence[str]) -> dict[str, int]:
    """Share `total` questions between the types as evenly as possible."""
    share, extra = divmod(total, len(types))
    counts = {t: share + (1 if i < extra else 0) for i, t in enumerate(types)}
    return {t: n for t, n in counts.items() if n}
