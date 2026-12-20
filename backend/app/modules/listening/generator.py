"""Listening sets: a script, its questions, and the recording."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.llm import ChatModel, get_chat_model
from app.usage import UsageLimitReached

from ..reading_listening.chain import (
    GenerationError,
    ask,
    build_questions,
    load_prompt,
    number,
    split_count,
)
from ..reading_listening.schemas import MAX_QUESTIONS, GenerateSettings, Question
from ..reading_listening.sessions import Content
from ..reading_listening.settings import pick_types
from .audio import save_audio
from .script import Script, find_turn
from .tts import Recording, get_synthesizer, record

log = logging.getLogger(__name__)
HERE = Path(__file__).parent
DEFAULT_COUNT = 10
DEFAULT_SECONDS = 240
SECONDS_PER_QUESTION = 15  # a short recording cannot hold ten answers
WORDS_PER_MINUTE = 155  # measured on the Google voices, with the pauses between turns
LENGTH_TOLERANCE = 0.15
QUESTION_TIME_SEC = 30  # to read the questions before the recording starts


@dataclass(frozen=True)
class Section:
    label: str
    situation: str
    speakers: str
    types: tuple[str, ...]


# The MVP is Sections 1 and 4. 2 and 3 work with an LLM but have no sample set.
SECTIONS = {
    1: Section(
        "Section 1: everyday conversation",
        "a conversation in an everyday situation, such as booking or asking for information.",
        "two people with different accents",
        ("form_completion", "table_completion", "note_completion"),
    ),
    2: Section(
        "Section 2: everyday monologue",
        "one person giving practical information, such as a guide describing local facilities.",
        "one person",
        ("note_completion", "table_completion"),
    ),
    3: Section(
        "Section 3: academic discussion",
        "students discussing an assignment, with or without their tutor.",
        "two or three people with different accents",
        ("note_completion", "table_completion"),
    ),
    4: Section(
        "Section 4: academic lecture",
        "part of a university lecture on an academic subject.",
        "one lecturer",
        ("note_completion",),
    ),
}
RULES = {
    "form_completion": '"question" is one line of a form: a label and a gap written as ______, '
    'e.g. "Postcode: ______".',
    "note_completion": '"question" is one line of notes with a gap written as ______.',
    "table_completion": '"question" is the cell text. It must contain a gap written as ______, '
    'e.g. "______ per person" or just "______". "row" and "column" are the headings of '
    "that cell. The questions together form one table.",
}
_ANSWER_RULE = (
    ' "answer_key" is words exactly as spoken in the text: one or two words and/or one number, '
    "never three words. Put any other words in the question. "
    "List the questions in the order the answers are heard."
)


def _write_script(
    llm: ChatModel, section: int, settings: GenerateSettings, seconds: int, facts: int
) -> Script:
    """Ask again if the length is wrong, then use the closest one."""
    details = SECTIONS[section]
    target = round(seconds * WORDS_PER_MINUTE / 60)
    words = range(round(target * (1 - LENGTH_TOLERANCE)), round(target * (1 + LENGTH_TOLERANCE)))
    prompt = load_prompt(
        HERE / "prompts" / "script.md",
        section=section,
        situation=details.situation,
        topic=settings.topic,
        difficulty=settings.difficulty,
        speakers=details.speakers,
        facts=facts,
        seconds=seconds,
        min_words=words[0],
        max_words=words[-1],
    )
    request = prompt
    scripts: list[Script] = []
    for _ in range(3):
        script = ask(llm, request, Script)
        scripts.append(script)
        if script.word_count() in words:
            break
        log.info("Script has %d words; wanted about %d", script.word_count(), target)
        request = (
            f"{prompt}\n\nYour last script had {script.word_count()} words. Rewrite it with "
            f"about {target} words:\n{script.model_dump_json()}"
        )
    return min(scripts, key=lambda s: abs(s.word_count() - target))


def _sample(section: int) -> tuple[Script, list[dict[str, Any]]]:
    path = HERE / "samples" / f"section_{section}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return Script.model_validate(data["script"]), data["questions"]


def _record(script: Script) -> Recording | None:
    try:
        synthesizer = get_synthesizer()
        return record(synthesizer, script.speakers, script.turns) if synthesizer else None
    except UsageLimitReached:
        return None  # the browser reads the script aloud instead
    except Exception as error:  # any provider or network failure
        log.exception("Text-to-speech failed")
        raise GenerationError("text-to-speech failed") from error


def _pick_section(settings: GenerateSettings) -> int:
    if settings.section:
        return settings.section
    asked = settings.sub_skill or "".join(settings.question_types)
    # Notes and maps alone suit the lecture; everything else suits Section 1.
    lecture = asked and "form" not in asked and "table" not in asked
    return 4 if lecture else 1


def generate(settings: GenerateSettings) -> Content:
    section = _pick_section(settings)
    types, notice = pick_types("listening", settings, default=SECTIONS[section].types)
    seconds = settings.audio_seconds or DEFAULT_SECONDS
    default_count = min(DEFAULT_COUNT, seconds // SECONDS_PER_QUESTION)
    total = min(settings.question_count or default_count, MAX_QUESTIONS)
    counts = split_count(total, types)

    llm = get_chat_model()
    stats: dict[str, int] = {}
    if llm is None:
        if section in (2, 3):
            raise GenerationError("Sections 2 and 3 need an LLM; set LLM_PROVIDER")
        script, rows = _sample(section)
        if settings.audio_seconds:
            notice = f"{notice or ''} The sample recording has a fixed length.".strip()
        questions = [
            Question(id="", sub_skill=f"listening.{t}", **row)
            for t, count in counts.items()
            for row in [r for r in rows if r["type"] == t][:count]
        ]
        if not questions:
            raise GenerationError(f"the Section {section} sample has no {types[0]} questions")
    else:
        script = _write_script(llm, section, settings, seconds, facts=total + 4)
        rules = {t: rule + _ANSWER_RULE for t, rule in RULES.items()}
        built = build_questions(
            llm, "listening", script.source(), counts, settings.difficulty, rules
        )
        questions, stats = built.questions, built.stats

    # Answers are heard in question order, as in the exam.
    turn_of = {id(q): find_turn(script.turns, q.evidence_sentence) for q in questions}
    questions = [q for q in questions if turn_of[id(q)] is not None]
    if not questions:
        raise GenerationError("no question could be matched to the script")
    questions.sort(key=lambda q: turn_of[id(q)])
    number(questions)
    return _content(section, script, questions, notice, stats, sample=llm is None)


def _content(
    section: int,
    script: Script,
    questions: list[Question],
    notice: str | None,
    stats: dict[str, int],
    sample: bool,
) -> Content:
    recording = _record(script)
    transcript: list[dict[str, Any]] = [t.model_dump() for t in script.turns]
    public: dict[str, Any] = {
        "source": "sample" if sample else "generated",
        "title": script.title,
        "section": section,
        "section_label": SECTIONS[section].label,
        "question_time_sec": QUESTION_TIME_SEC,
        "has_audio": recording is not None,
        "notice": notice,
    }
    private: dict[str, Any] = {"transcript": transcript}
    if recording:
        for turn, (start, end) in zip(transcript, recording.times, strict=True):
            turn |= {"start_sec": start, "end_sec": end}
        private["timestamps"] = {
            q.id: {
                key: transcript[find_turn(script.turns, q.evidence_sentence)][key]
                for key in ("start_sec", "end_sec")
            }
            for q in questions
        }
        private["audio"] = f"{uuid4().hex}.wav"
        save_audio(private["audio"], recording.wav)
    else:
        # Without TTS, or with no free allowance left, the browser reads it aloud.
        accents = {s.name: s.accent for s in script.speakers}
        public["browser_script"] = [t | {"accent": accents[t["speaker"]]} for t in transcript]
    return Content(f"section_{section}", public, private, questions, stats)
