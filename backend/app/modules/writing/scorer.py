import json
import math
import re
from collections import Counter
from typing import Any

from app.llm import get_chat_model


def round_half(value: float) -> float:
    return math.floor(value * 2 + 0.5) / 2


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text, flags=re.UNICODE))


def _text(reply: Any) -> str:
    content = getattr(reply, "content", reply)
    return content if isinstance(content, str) else str(content)


def _llm_score(essay: str, task: int, module_type: str) -> dict[str, float] | None:
    llm = get_chat_model(temperature=0)
    if llm is None:
        return None
    prompt = (
        "You are an IELTS Writing examiner. Score the essay using the official public band "
        "descriptors for Task 1 Task Achievement or Task 2 Task Response, Coherence and "
        "Cohesion, Lexical Resource, and Grammatical Range and Accuracy. "
        f"This is Academic Task {task}, module type {module_type}. "
        "Reply with ONLY JSON containing tr, cc, lr, gra, with 0-9 bands in 0.5 steps.\n\n"
        f"Essay:\n{essay}"
    )
    try:
        match = re.search(
            r"\{.*\}", re.sub(r"```(?:json)?", "", _text(llm.invoke(prompt))), re.DOTALL
        )
        data = json.loads(match.group(0)) if match else {}
        result: dict[str, float] = {}
        for key in ("tr", "cc", "lr", "gra"):
            value = data.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                result[key] = round_half(min(9.0, max(0.0, float(value))))
        return result if set(result) == {"tr", "cc", "lr", "gra"} else None
    except Exception:  # noqa: BLE001 - scoring must remain available without an LLM
        return None


def _heuristic(essay: str, task: int, offset: float = 0.0) -> dict[str, float]:
    count = word_count(essay)
    target = 150 if task == 1 else 250
    sentences = [s for s in re.split(r"[.!?]+", essay) if s.strip()]
    words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", essay.lower())
    unique = len(set(words))
    ttr = unique / max(count, 1)
    linking = len(
        re.findall(
            r"\b(however|therefore|moreover|furthermore|in addition|"
            r"for example|on the other hand)\b",
            essay.lower(),
        )
    )
    long_sentences = sum(1 for s in sentences if word_count(s) >= 18)

    length_band = 4.5 if count < target * 0.6 else 5.5 if count < target else 6.5
    tr = round_half(min(7.5, length_band + (0.5 if linking > 0 else 0) + offset))
    cc = round_half(
        min(7.5, 5.0 + min(1.5, linking * 0.5) + (0.5 if len(sentences) >= 4 else 0) - offset)
    )
    lr = round_half(min(7.5, 5.0 + min(1.5, ttr * 3) + (0.5 if unique >= 40 else 0)))
    gra = round_half(
        min(
            7.5, 5.0 + (0.5 if len(sentences) >= 4 else 0) + (0.5 if long_sentences else 0) + offset
        )
    )
    return {"tr": tr, "cc": cc, "lr": lr, "gra": gra}


def score_essay(essay: str, task: int, module_type: str = "academic") -> dict[str, Any]:
    judgments = [
        _heuristic(essay, task, -0.5),
        _heuristic(essay, task),
        _heuristic(essay, task, 0.5),
    ]
    llm_results = [_llm_score(essay, task, module_type) for _ in range(3)]
    llm_results = [result for result in llm_results if result is not None]
    if len(llm_results) == 3:
        judgments = llm_results
    # Median-of-three is equivalent to one repeated score in the deterministic fallback.
    criteria = {key: sorted(j[key] for j in judgments)[1] for key in ("tr", "cc", "lr", "gra")}

    count = word_count(essay)
    target = 150 if task == 1 else 250
    repeated = [
        word
        for word, frequency in Counter(re.findall(r"\b[a-z]{4,}\b", essay.lower())).items()
        if frequency >= 4
    ]
    errors: list[str] = []
    if count < target:
        errors.append("under_word_limit")
    if re.search(r"\b(their|its)\b.*\b(is)\b", essay.lower()):
        errors.append("subject_verb_agreement")
    if re.search(r"\b(dont|cant|wont)\b", essay.lower()):
        errors.append("informal_register")
    if re.search(r"\b(a|an)\s+(information|advice|evidence)\b", essay.lower()):
        errors.append("articles")
    if len(repeated) >= 3:
        errors.append("repetition")

    sentences = [sentence.strip() for sentence in re.split(r"[.!?]+", essay) if sentence.strip()]
    comments = []
    for index, sentence in enumerate(sentences[:8], start=1):
        lower = sentence.lower()
        if re.search(r"\b(a|an)\s+(information|advice|evidence)\b", lower):
            comments.append(
                {
                    "sentence": index,
                    "category": "articles",
                    "comment": "Check whether the noun is countable.",
                }
            )
        if re.search(r"\b(dont|cant|wont)\b", lower):
            comments.append(
                {
                    "sentence": index,
                    "category": "register",
                    "comment": "Use a formal register in IELTS Writing.",
                }
            )
        if len(sentence.split()) > 35:
            comments.append(
                {
                    "sentence": index,
                    "category": "grammar",
                    "comment": "Consider splitting this long sentence for clarity.",
                }
            )

    structure = {
        "paragraphs": len([p for p in essay.split("\n\n") if p.strip()]),
        "topic_sentences": sum(
            1
            for paragraph in essay.split("\n\n")
            if re.match(
                r"^\s*(first|second|however|on the other hand|in conclusion|to begin)",
                paragraph.lower(),
            )
        ),
        "linking_devices": len(
            re.findall(
                r"\b(however|therefore|moreover|furthermore|in addition|"
                r"for example|on the other hand)\b",
                essay.lower(),
            )
        ),
    }

    band = round_half(sum(criteria.values()) / 4)
    return {
        "band": band,
        "criteria": criteria,
        "word_count": count,
        "minimum_words": target,
        "under_word_limit": count < target,
        "error_tags": sorted(set(errors)),
        "sentence_feedback": comments,
        "paragraph_structure": structure,
        "repeated_words": sorted(set(repeated))[:10],
    }
