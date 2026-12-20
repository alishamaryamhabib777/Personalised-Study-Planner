import re
from typing import Any

from app.llm import get_chat_model


def model_answer(prompt: str, task: int) -> str | None:
    llm = get_chat_model(temperature=0.7)
    if llm is None:
        target = 150 if task == 1 else 250
        return (
            f"This is a Band 8-style response outline (at least {target} words). "
            "Present a clear position or overview, develop each main point with relevant examples, "
            "organise paragraphs with explicit linking, use precise and flexible vocabulary, "
            "and vary simple and complex grammatical structures."
        )
    response = (
        "Write a rewritten Band 8 IELTS Writing response for this prompt. "
        "Use formal English, clear paragraphing, precise evidence or examples, "
        "and natural lexical and grammatical variation.\n\n"
        f"Prompt:\n{prompt}"
    )
    try:
        reply = llm.invoke(response)
        content = getattr(reply, "content", reply)
        return content if isinstance(content, str) else str(content)
    except Exception:  # noqa: BLE001 - feedback is optional
        return None


def revision_diff(
    previous_essay: str | None,
    previous_criteria: dict[str, float] | None,
    current_essay: str,
    current_criteria: dict[str, float],
) -> dict[str, Any] | None:
    if previous_essay is None and previous_criteria is None:
        return None

    old_words = set(re.findall(r"\b[\w'-]+\b", previous_essay or "", flags=re.UNICODE))
    new_words = set(re.findall(r"\b[\w'-]+\b", current_essay, flags=re.UNICODE))
    criterion_changes = {}
    if previous_criteria:
        for key in ("tr", "cc", "lr", "gra"):
            old = previous_criteria.get(key)
            if isinstance(old, (int, float)):
                criterion_changes[key] = round(float(current_criteria[key]) - float(old), 1)

    return {
        "added_words": len(new_words - old_words),
        "removed_words": len(old_words - new_words),
        "criterion_changes": criterion_changes,
    }
