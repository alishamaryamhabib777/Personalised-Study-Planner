"""Reading sets: a passage, its questions, and the validator that checks them."""

import json
import logging
from pathlib import Path

from pydantic import BaseModel

from app.llm import ChatModel, get_chat_model

from ..reading_listening.chain import (
    GenerationError,
    ask,
    build_questions,
    load_prompt,
    number,
    split_count,
)
from ..reading_listening.schemas import (
    MAX_QUESTIONS,
    READING_TYPES,
    GenerateSettings,
    Question,
)
from ..reading_listening.sessions import Content
from ..reading_listening.settings import pick_types

log = logging.getLogger(__name__)
HERE = Path(__file__).parent
WORDS = range(700, 901)
TARGET_WORDS = 800
PARAGRAPHS = range(6, 11)
DEFAULT_COUNT = 13
STYLES = {
    "academic": "Use the style of a serious magazine or journal article for non-specialists.",
    "general_training": "Use the style of a general-interest article about everyday life or work.",
}
RULES = {
    "mcq": '"options" is a list of four: [{"key": "A", "text": "..."}, '
    '{"key": "B", "text": "..."}, {"key": "C", "text": "..."}, {"key": "D", "text": "..."}]. '
    "Wrong options are plausible but clearly wrong "
    'according to the text. "answer_key" is the letter.',
    "tfng": '"question" is a statement. "answer_key" is TRUE, FALSE or NOT GIVEN; use a mix of '
    "all three. FALSE contradicts the text. NOT GIVEN is about something the text mentions but "
    'does not settle; its "evidence_sentence" is the closest related sentence.',
    "matching_headings": '"question" is "Paragraph X" with the paragraph letter; use each '
    'paragraph at most once. "options" is the same list for every question: one heading per '
    "paragraph asked about plus three extra headings, with keys i, ii, iii, iv and so on, "
    'written as [{"key": "i", "text": "..."}, {"key": "ii", "text": "..."}]. '
    '"answer_key" is the key of the heading that gives the main idea.',
    "sentence_completion": '"question" is a sentence with one gap written as ______. '
    '"answer_key" is the missing words exactly as in the text: at most two words and/or a number.',
    "short_answer": '"question" is a direct question. "answer_key" is words exactly as in the '
    "text: at most two words and/or a number.",
}


class _Passage(BaseModel):
    title: str
    paragraphs: list[str]


def _label(paragraphs: list[str]) -> list[dict[str, str]]:
    return [{"label": chr(ord("A") + i), "text": p} for i, p in enumerate(paragraphs)]


def _source(paragraphs: list[dict[str, str]]) -> str:
    return "\n\n".join(f"Paragraph {p['label']}\n{p['text']}" for p in paragraphs)


def _write_passage(llm: ChatModel, settings: GenerateSettings, paragraphs: int) -> _Passage:
    prompt = load_prompt(
        HERE / "prompts" / "passage.md",
        module_type=settings.module_type.replace("_", " "),
        topic=settings.topic,
        difficulty=settings.difficulty,
        style=STYLES[settings.module_type],
        paragraphs=paragraphs,
        paragraph_words=TARGET_WORDS // paragraphs,
    )
    request = prompt
    for _ in range(3):
        passage = ask(llm, request, _Passage)
        words = sum(len(p.split()) for p in passage.paragraphs)
        if words in WORDS and len(passage.paragraphs) in PARAGRAPHS:
            return passage
        log.info("Passage has %d words in %d paragraphs", words, len(passage.paragraphs))
        request = (
            f"{prompt}\n\nYour last passage had {words} words in {len(passage.paragraphs)} "
            f"paragraphs. Rewrite it with 750 to 850 words in {paragraphs} paragraphs, "
            f"about {TARGET_WORDS // paragraphs} words each:\n{passage.model_dump_json()}"
        )
    raise GenerationError("the passage was not 700-900 words long")


def _sample(counts: dict[str, int]) -> Content:
    """The bundled set, used while no LLM is configured."""
    data = json.loads((HERE / "samples" / "coral_reefs.json").read_text(encoding="utf-8"))
    questions: list[Question] = []
    for type_name, count in counts.items():
        of_type = [q for q in data["questions"] if q["type"] == type_name]
        questions += [
            Question(id="", sub_skill=f"reading.{type_name}", **q) for q in of_type[:count]
        ]
    number(questions)
    public = {
        "source": "sample",
        "title": data["title"],
        "paragraphs": _label(data["paragraphs"]),
    }
    return Content(type="passage", public=public, private={}, questions=questions)


def generate(settings: GenerateSettings) -> Content:
    types, notice = pick_types("reading", settings, default=tuple(READING_TYPES))
    total = min(settings.question_count or DEFAULT_COUNT, MAX_QUESTIONS)
    counts = split_count(total, types)
    if "matching_headings" in counts:  # at most one heading question per paragraph
        counts["matching_headings"] = min(counts["matching_headings"], PARAGRAPHS[-1])

    llm = get_chat_model()
    if llm is None:
        content = _sample(counts)
    else:
        paragraphs = min(max(7, counts.get("matching_headings", 0)), PARAGRAPHS[-1])
        passage = _write_passage(llm, settings, paragraphs)
        labelled = _label(passage.paragraphs)
        built = build_questions(
            llm, "reading", _source(labelled), counts, settings.difficulty, RULES
        )
        content = Content(
            type="passage",
            public={"source": "generated", "title": passage.title, "paragraphs": labelled},
            private={},
            questions=built.questions,
            stats=built.stats,
        )
    content.public["notice"] = notice
    return content
