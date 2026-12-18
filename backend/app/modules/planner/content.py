"""Content agent: ask the skill modules to generate the content for tasks."""

import logging
import zlib
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from typing import Any, Protocol

from app.modules.planner.params import PARAMS, PlannerParams
from app.modules.planner.planner import Status, Task, TaskType

log = logging.getLogger(__name__)


class GenerateError(Exception):
    """A skill module could not generate content."""


class Generator(Protocol):
    def generate(self, skill: str, request: dict[str, Any]) -> str:
        """Call POST /api/{skill}/generate and return the content id."""
        ...


def generate_request(
    task: Task, user_id: str, params: PlannerParams = PARAMS, module_type: str = "academic"
) -> dict[str, Any]:
    """The body sent to /generate. See docs/integration-contract.md."""
    topics = params.content.topics
    # The same task always gets the same topic, and topics rotate between tasks.
    topic = topics[zlib.crc32(task.id.encode()) % len(topics)]
    request: dict[str, Any] = {
        "user_id": user_id,
        "module_type": module_type,
        "planned_task_id": task.id,
        "task_type": task.task_type.value,
        "sub_skill": None if task.task_type is TaskType.DIAGNOSTIC else task.sub_skill.id,
        "topic": topic,
        "minutes": task.minutes,
        **task.settings,
    }
    return request


def request_content(
    tasks: Sequence[Task],
    day: date,
    user_id: str,
    generator: Generator,
    params: PlannerParams = PARAMS,
    module_type: str = "academic",
) -> tuple[list[Task], list[str]]:
    """Generate content for the pending tasks on `day` that have none yet.

    Returns the tasks and the ids of tasks whose content failed. A failed task
    keeps no content id, and its module generates content when it is started.
    """
    failed: list[str] = []

    def with_content(task: Task) -> Task:
        if task.date != day or task.status is not Status.PENDING or task.content_id:
            return task
        request = generate_request(task, user_id, params, module_type)
        for _ in range(params.content.retries + 1):
            try:
                return replace(task, content_id=generator.generate(task.skill, request))
            except GenerateError as error:
                last_error = error
        log.warning("No content for task %s: %s", task.id, last_error)
        failed.append(task.id)
        return task

    return [with_content(t) for t in tasks], failed


class FlaskGenerator:
    """Calls the skill modules inside the same Flask app (the default)."""

    def __init__(self, app: Any) -> None:
        self.app = app

    def generate(self, skill: str, request: dict[str, Any]) -> str:
        response = self.app.test_client().post(f"/api/{skill}/generate", json=request)
        body = response.get_json(silent=True) or {}
        # The contract asks for content_id; session_id is what Speaking sends today.
        content_id = body.get("content_id") or body.get("session_id")
        if response.status_code >= 400 or not isinstance(content_id, str):
            raise GenerateError(f"{skill} /generate answered {response.status_code}")
        return content_id
