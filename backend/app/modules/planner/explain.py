"""Ask an LLM to reword the planner's "why this task" notes.

The planner always writes a factual note first, so the plan still works when
no LLM is set up or the LLM gives a bad reply.
"""

import json
import logging
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from typing import Any, Protocol

from app.modules.planner.params import PARAMS, PlannerParams
from app.modules.planner.planner import Status, Task
from app.modules.planner.taxonomy import CONFIG_DIR

log = logging.getLogger(__name__)
PROMPT = (CONFIG_DIR / "prompts" / "why_this_task.md").read_text(encoding="utf-8")


class ChatModel(Protocol):
    """Any LangChain chat model; only invoke() is used."""

    def invoke(self, input: Any) -> Any: ...


def explain_tasks(
    tasks: Sequence[Task],
    day: date,
    llm: ChatModel | None,
    params: PlannerParams = PARAMS,
) -> list[Task]:
    """Reword the notes of the pending tasks on `day`. Other tasks are unchanged."""
    chosen = [t for t in tasks if t.date == day and t.status is Status.PENDING]
    if llm is None or not chosen:
        return list(tasks)
    limit = params.explain.max_length
    facts = [
        {
            "id": t.id,
            "task": t.task_type.value,
            "skill": t.skill,
            "focus": t.sub_skill.name,
            "minutes": t.minutes,
            "facts": t.reason,
        }
        for t in chosen
    ]
    try:
        reply = llm.invoke(
            [
                ("system", PROMPT.format(max_length=limit)),
                ("human", json.dumps(facts)),
            ]
        )
        notes = _parse(getattr(reply, "content", reply))
    except Exception:  # noqa: BLE001 - any LLM failure falls back to the facts
        log.warning("LLM failed to write task notes; keeping the planner's notes")
        return list(tasks)

    ids = {t.id for t in chosen}

    def reworded(task: Task) -> Task:
        note = notes.get(task.id)
        if task.id in ids and isinstance(note, str) and 0 < len(note.strip()) <= limit:
            return replace(task, reason=note.strip())
        return task

    return [reworded(t) for t in tasks]


def _parse(text: Any) -> dict[str, Any]:
    text = str(text).strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    notes = json.loads(text)
    if not isinstance(notes, dict):
        raise TypeError("expected a JSON object")
    return notes
