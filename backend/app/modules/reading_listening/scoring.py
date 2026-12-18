"""Check answers against the key. Pure functions, no database or LLM."""

import json
import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

from .schemas import TYPES, Question

_SPELLING: dict[str, str] = json.loads(
    (Path(__file__).parent / "config" / "spelling.json").read_text(encoding="utf-8")
)
_SPELLING.pop("_note", None)
_NUMBERS = {
    word: str(number)
    for number, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve".split()
    )
}
_TFNG = {
    "t": "TRUE",
    "true": "TRUE",
    "f": "FALSE",
    "false": "FALSE",
    "ng": "NOT GIVEN",
    "not given": "NOT GIVEN",
}
_NUMBER = re.compile(r"[£$€]?\d[\d.,:/-]*(?:%|st|nd|rd|th|am|pm)?", re.IGNORECASE)


@dataclass(frozen=True)
class Marked:
    correct: bool
    error_tag: str | None = None


def question_kind(question: Question) -> str:
    skill, name = question.sub_skill.split(".", 1)
    return TYPES[skill][name].kind


def tfng(answer: str) -> str | None:
    return _TFNG.get(" ".join(answer.split()).lower())


def normalise(text: str) -> str:
    """One form for answers that should count as equal: case, spacing, hyphens,
    British/American spelling, small numbers, currency signs, a leading article."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    text = re.sub(r"[£$€]", "", text).replace("per cent", "%").replace("percent", "%")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    text = re.sub(r"(?<=\d):(?=\d)", ".", text)
    text = re.sub(r"(?<=\w)[-–](?=\w)", " ", text)
    text = re.sub(r"\s+%", "%", text)
    words = [w.strip(".,;:!?\"'()") for w in text.split()]
    words = [_NUMBERS.get(w, _SPELLING.get(w, w)) for w in words if w]
    if len(words) > 1 and words[0] in {"a", "an", "the"}:
        words = words[1:]
    return re.sub(r"(?<=\d) (?=\d)", "", " ".join(words))


def within_limit(answer: str, max_words: int) -> bool:
    """NO MORE THAN n WORDS AND/OR A NUMBER. A hyphenated word is one word, and
    digit groups next to each other ("0771 555 019") are one number."""
    words = numbers = 0
    previous_was_number = False
    for token in answer.split():
        is_number = _NUMBER.fullmatch(token) is not None
        if not is_number:
            words += 1
        elif not previous_was_number:
            numbers += 1
        previous_was_number = is_number
    return words <= max_words and numbers <= 1


def _looks_misspelt(answer: str, accepted: set[str]) -> bool:
    return len(answer) >= 4 and any(
        not re.search(r"\d", key) and SequenceMatcher(None, answer, key).ratio() >= 0.8
        for key in accepted
    )


def mark(question: Question, answer: str | None) -> Marked:
    answer = (answer or "").strip()
    if not answer:
        return Marked(False, "unanswered")

    kind = question_kind(question)
    if kind == "choice":
        return Marked(answer.casefold() == question.answer_key.strip().casefold())
    if kind == "tfng":
        given, key = tfng(answer), tfng(question.answer_key)
        if given is not None and given == key:
            return Marked(True)
        return Marked(False, "misread_not_given" if "NOT GIVEN" in (given, key) else None)

    if question.max_words is not None and not within_limit(answer, question.max_words):
        return Marked(False, "word_limit_exceeded")
    accepted = {normalise(a) for a in (question.answer_key, *question.accepted_variants)}
    given = normalise(answer)
    if given and given in accepted:
        return Marked(True)
    return Marked(False, "spelling" if _looks_misspelt(given, accepted) else None)
