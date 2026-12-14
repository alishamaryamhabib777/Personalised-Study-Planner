"""Band predictor: measured features (+ optional LLM judgment) -> four IELTS criteria.

Criteria keys (used in the attempt event):
  fc = Fluency and Coherence, lr = Lexical Resource,
  gra = Grammatical Range and Accuracy, pr = Pronunciation.

The rules below are a transparent first version. Tune them against human-marked samples
(the plan's week-14 evaluation) and report the mean absolute error.
"""

import math
from typing import Any

from .analysis import Features

DEFAULT_WPM_NO_TIMING = 130  # used to estimate rates when there is no timing data


def round_half(x: float) -> float:
    """Round to nearest 0.5 the IELTS way (6.25 -> 6.5, 6.75 -> 7.0)."""
    return math.floor(x * 2 + 0.5) / 2


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _minutes(f: Features) -> float:
    if f.duration_sec:
        return f.duration_sec / 60
    return max(f.total_words, 1) / DEFAULT_WPM_NO_TIMING


def fluency_band(f: Features) -> float:
    mins = _minutes(f)
    score = 8.0
    if f.wpm is not None:
        if f.wpm < 80:
            score -= 2.0
        elif f.wpm < 100:
            score -= 1.0
        elif f.wpm < 120:
            score -= 0.5
        elif f.wpm > 200:
            score -= 0.5
    score -= min(2.0, 0.25 * max(0.0, f.fillers / mins - 1.5))
    score -= min(2.0, 0.5 * max(0.0, f.pauses_over_1s / mins - 1.5))
    score -= min(1.0, 0.5 * max(0.0, f.self_corrections / mins - 1.0))
    return round_half(_clamp(score, 2.0, 9.0))


def lexical_band(f: Features) -> float:
    variety = _clamp((f.root_ttr - 3.0) / 4.0, 0, 1) * 3.0
    uncommon = _clamp(f.long_word_share / 0.15, 0, 1) * 2.0  # long words as a rough proxy
    return round_half(_clamp(4.0 + variety + uncommon, 2.0, 9.0))


def grammar_band(f: Features) -> float:
    range_part = _clamp(f.clause_markers_per_100 / 6.0, 0, 1) * 3.0
    errors_per_100 = f.grammar_errors / max(f.total_words, 1) * 100
    accuracy = _clamp(2.0 - 0.5 * errors_per_100, 0, 2)
    return round_half(_clamp(4.0 + range_part + accuracy, 2.0, 9.0))


def pronunciation_band(f: Features) -> float:
    """Word-level ASR confidence as a first proxy (a pronunciation model is a stretch goal)."""
    if f.avg_confidence is None:
        return 6.0  # unknown; flagged in the feedback
    return round_half(_clamp(4.0 + _clamp((f.avg_confidence - 0.6) / 0.35, 0, 1) * 4.5, 2.0, 9.0))


def llm_judge(transcript: str, features: Features) -> dict[str, float] | None:
    """TODO: call the LLM (LangChain) with the public band descriptors + anchor transcripts.

    Return {"fc": .., "lr": .., "gra": .., "pr": ..} or None while this is a stub.
    """
    return None


def predict(f: Features, transcript: str = "") -> dict[str, Any]:
    measured = {
        "fc": fluency_band(f),
        "lr": lexical_band(f),
        "gra": grammar_band(f),
        "pr": pronunciation_band(f),
    }
    llm = llm_judge(transcript, f)
    if llm:
        criteria = {k: round_half(0.6 * measured[k] + 0.4 * llm[k]) for k in measured}
    else:
        criteria = measured

    overall = round_half(sum(criteria.values()) / 4)
    mins = _minutes(f)

    tags: list[str] = []
    if f.fillers / mins > 2.5:
        tags.append("filler_words")
    if f.pauses_over_1s / mins > 2:
        tags.append("long_pauses")
    if f.self_corrections / mins > 2:
        tags.append("self_corrections")
    if criteria["lr"] < 6:
        tags.append("limited_vocabulary")
    if f.grammar_errors >= 2:
        tags.append("grammar_errors")
    if f.avg_confidence is not None and criteria["pr"] < 6:
        tags.append("low_pronunciation_confidence")

    shown_min = f"{mins:.1f}".rstrip("0").rstrip(".")
    feedback = {
        "fc": (
            f"Fluency and Coherence {criteria['fc']} - {f.fillers} fillers, "
            f"{f.pauses_over_1s} long pauses and {f.self_corrections} self-corrections in "
            f"{shown_min} min; aim for under 5 fillers and 2 long pauses per 2 minutes."
        ),
        "lr": (
            f"Lexical Resource {criteria['lr']} - {f.distinct_words} distinct words out of "
            f"{f.total_words}; try less common topic words and collocations."
        ),
        "gra": (
            f"Grammatical Range and Accuracy {criteria['gra']} - "
            f"{f.grammar_errors} likely errors found; use more complex sentences "
            f"(because, although, which...)."
        ),
        "pr": (
            f"Pronunciation {criteria['pr']} - "
            + (
                f"average recognition confidence {f.avg_confidence}."
                if f.avg_confidence is not None
                else "no confidence data, so this score is a default; supply word confidences."
            )
        ),
    }
    return {"overall": overall, "criteria": criteria, "error_tags": tags, "feedback": feedback}
