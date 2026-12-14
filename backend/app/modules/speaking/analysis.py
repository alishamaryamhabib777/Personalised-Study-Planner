"""Speech analysis: measurable features from a transcript with word timestamps.

Pure Python, no Flask, so it is easy to unit test. Input comes from speech-to-text
(Whisper or Google Speech-to-Text) as word, start, end, confidence.

All heuristics here are first-pass proxies. Calibrate against human-marked samples.
"""

import math
import re
from dataclasses import dataclass
from typing import Any


@dataclass
class Token:
    text: str
    start: float | None = None
    end: float | None = None
    confidence: float | None = None


@dataclass
class Features:
    total_words: int
    duration_sec: float | None
    wpm: float | None
    pauses_over_1s: int
    fillers: int
    self_corrections: int
    distinct_words: int
    root_ttr: float
    long_word_share: float
    clause_markers_per_100: float
    grammar_errors: int
    avg_confidence: float | None


FILLER_WORDS = {"um", "uh", "er", "erm", "ah", "hmm", "uhm"}
# "like" counts as a filler only after these words (avoids counting "I like football")
LIKE_FILLER_PREV = {"was", "is", "were", "just", "so", "and", "but", "its", "it's", "like"}
REPEAT_IGNORE = {"very", "really", "so", "that", "had"}
CLAUSE_MARKERS = {
    "because", "although", "though", "which", "who", "if", "when", "while",
    "whereas", "unless", "however", "since",
}  # fmt: skip
GRAMMAR_PATTERNS = [
    r"\b(he|she|it) (don't|have|are|do)\b",
    r"\bi (is|are|has)\b",
    r"\bmore (better|easier|cheaper|bigger|faster)\b",
    r"\b(they|we|you) (is|was)\b",
    r"\b(people|children) (is|was)\b",
]
PAUSE_SECONDS = 1.0


def normalize(word: str) -> str:
    return re.sub(r"[^a-z']", "", word.lower())


def tokens_from_transcript(transcript: str) -> list[Token]:
    """No timestamps available: timing-based features will be skipped."""
    return [Token(text=w) for w in transcript.split()]


def analyze(
    tokens: list[Token], duration_sec: float | None = None
) -> tuple[Features, list[dict[str, Any]]]:
    """Return (features, marked_tokens). marked_tokens drives the highlighted transcript."""
    toks = [t for t in tokens if normalize(t.text)]
    norm = [normalize(t.text) for t in toks]
    n = len(toks)

    marks: list[dict[str, Any]] = [
        {
            "word": t.text, "filler": False, "self_correction": False,
            "pause_before": False, "low_confidence": False,
        }
        for t in toks
    ]  # fmt: skip

    fillers = 0
    self_corrections = 0
    pauses = 0
    i = 0
    while i < n:
        w = norm[i]
        nxt = norm[i + 1] if i + 1 < n else ""
        prev = norm[i - 1] if i > 0 else ""

        if w in FILLER_WORDS or (w == "like" and prev in LIKE_FILLER_PREV):
            fillers += 1
            marks[i]["filler"] = True
        elif w == "you" and nxt == "know":
            fillers += 1
            marks[i]["filler"] = marks[i + 1]["filler"] = True
            i += 1
        elif w == "i" and nxt == "mean":
            self_corrections += 1
            marks[i]["self_correction"] = marks[i + 1]["self_correction"] = True
            i += 1
        elif w == "sorry" or (w == "or" and nxt == "rather"):
            self_corrections += 1
            marks[i]["self_correction"] = True
        elif i > 0 and w == prev and w not in REPEAT_IGNORE:
            self_corrections += 1
            marks[i]["self_correction"] = True
        i += 1

    for i in range(1, n):
        a, b = toks[i - 1].end, toks[i].start
        if a is not None and b is not None and b - a > PAUSE_SECONDS:
            pauses += 1
            marks[i]["pause_before"] = True

    confs = [t.confidence for t in toks if t.confidence is not None]
    avg_conf = sum(confs) / len(confs) if confs else None
    for i, t in enumerate(toks):
        if t.confidence is not None and t.confidence < 0.6:
            marks[i]["low_confidence"] = True

    starts = [t.start for t in toks if t.start is not None]
    ends = [t.end for t in toks if t.end is not None]
    if starts and ends and max(ends) > min(starts):
        dur: float | None = max(ends) - min(starts)
    else:
        dur = duration_sec if duration_sec and duration_sec > 0 else None
    wpm = n / dur * 60 if dur and n else None

    distinct = len(set(norm))
    root_ttr = distinct / math.sqrt(n) if n else 0.0
    long_share = sum(1 for w in norm if len(w) >= 7) / n if n else 0.0
    clause_per_100 = sum(1 for w in norm if w in CLAUSE_MARKERS) / n * 100 if n else 0.0

    text = " ".join(norm)
    errors = sum(len(re.findall(p, text)) for p in GRAMMAR_PATTERNS)

    features = Features(
        total_words=n,
        duration_sec=round(dur, 1) if dur else None,
        wpm=round(wpm, 1) if wpm else None,
        pauses_over_1s=pauses,
        fillers=fillers,
        self_corrections=self_corrections,
        distinct_words=distinct,
        root_ttr=round(root_ttr, 2),
        long_word_share=round(long_share, 3),
        clause_markers_per_100=round(clause_per_100, 2),
        grammar_errors=errors,
        avg_confidence=round(avg_conf, 3) if avg_conf is not None else None,
    )
    return features, marks
