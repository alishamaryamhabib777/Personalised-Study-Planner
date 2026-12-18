import json
from datetime import timedelta
from typing import Any

import pytest
from helpers import MONDAY, attempt, goal
from langchain_core.messages import AIMessage

from app.modules.planner.content import GenerateError, generate_request, request_content
from app.modules.planner.explain import explain_tasks
from app.modules.planner.graph import build_graph
from app.modules.planner.planner import (
    Status,
    TaskType,
    build_plan,
)
from app.modules.planner.taxonomy import SKILLS

HISTORY = [attempt(skill, 6.0, MONDAY - timedelta(days=1)) for skill in SKILLS]


class FakeLLM:
    """Answers like a chat model, or fails, or returns text that is not JSON."""

    def __init__(self, mode: str = "ok") -> None:
        self.mode = mode
        self.calls = 0

    def invoke(self, messages: list[tuple[str, str]]) -> AIMessage:
        self.calls += 1
        if self.mode == "error":
            raise RuntimeError("service down")
        if self.mode == "not_json":
            return AIMessage(content="Sure! Here are your notes.")
        tasks = json.loads(messages[-1][1])
        notes = {t["id"]: f"Friendly note for {t['focus']}." for t in tasks}
        notes[tasks[0]["id"]] = "x" * 500  # too long, must be ignored
        return AIMessage(content="```json\n" + json.dumps(notes) + "\n```")


class FakeGenerator:
    def __init__(self, failures: int = 0) -> None:
        self.failures = failures
        self.requests: list[tuple[str, dict[str, Any]]] = []

    def generate(self, skill: str, request: dict[str, Any]) -> str:
        self.requests.append((skill, request))
        if self.failures:
            self.failures -= 1
            raise GenerateError("busy")
        return f"c_{len(self.requests)}"


def run(trigger: str, **state: Any) -> dict[str, Any]:
    llm = state.pop("llm", None)
    generator = state.pop("generator", None)
    values = {"trigger": trigger, "user_id": "u_1", "goal": goal(), "today": MONDAY}
    return build_graph(llm, generator).invoke(values | state)


# --- the note writer ---


def test_llm_rewords_only_todays_notes_within_the_limit() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    new = explain_tasks(plan, MONDAY, FakeLLM())
    today = [t for t in new if t.date == MONDAY]
    assert today[0].reason == plan[0].reason  # the 500-character note was refused
    assert all(t.reason.startswith("Friendly note") for t in today[1:])
    assert [t for t in new if t.date > MONDAY] == [t for t in plan if t.date > MONDAY]


@pytest.mark.parametrize("mode", ["error", "not_json"])
def test_bad_llm_keeps_the_planner_notes(mode: str) -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    assert explain_tasks(plan, MONDAY, FakeLLM(mode)) == plan


# --- the content agent ---


def test_content_request_carries_the_task_settings() -> None:
    task = build_plan(goal(), HISTORY, MONDAY)[0]
    request = generate_request(task, "u_1")
    assert request["planned_task_id"] == task.id
    assert request["sub_skill"] == task.sub_skill.id
    assert request["difficulty"] == task.settings["difficulty"]
    assert request["topic"] == generate_request(task, "u_1")["topic"]


def test_content_is_made_for_todays_tasks_only() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    new, failed = request_content(plan, MONDAY, "u_1", FakeGenerator())
    assert failed == []
    assert all(t.content_id for t in new if t.date == MONDAY)
    assert not any(t.content_id for t in new if t.date > MONDAY)


def test_content_is_retried_twice_then_left_empty() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    first = plan[0]
    _, failed = request_content([first], MONDAY, "u_1", FakeGenerator(failures=3))
    assert failed == [first.id]
    new, failed = request_content([first], MONDAY, "u_1", FakeGenerator(failures=2))
    assert failed == []
    assert new[0].content_id


# --- the whole graph ---


def test_new_plan_starts_with_the_40_minute_test() -> None:
    result = run("new_plan", history=[], llm=FakeLLM(), generator=FakeGenerator())
    today = [t for t in result["tasks"] if t.date == MONDAY]
    tests = [t for t in today if t.task_type is TaskType.DIAGNOSTIC]
    assert {t.skill for t in tests} == set(SKILLS)
    assert sum(t.minutes for t in tests) == 40
    assert all(t.content_id for t in today)
    assert all(t.reason.startswith("Friendly note") for t in today[1:])


def test_short_days_split_the_starting_test() -> None:
    result = run("new_plan", history=[], goal=goal(minutes_per_day=15))
    tests = [t for t in result["tasks"] if t.task_type is TaskType.DIAGNOSTIC]
    assert len(tests) == 4
    assert len({t.date for t in tests}) == 4


def test_attempt_replans_without_llm_or_content() -> None:
    llm, generator = FakeLLM(), FakeGenerator()
    plan = build_plan(goal(), HISTORY, MONDAY)
    event = attempt("writing", 8.0, planned_task_id=plan[0].id)
    result = run(
        "attempt",
        history=HISTORY,
        event=event,
        tasks=plan,
        llm=llm,
        generator=generator,
    )
    assert result["status"] == "accepted"
    assert result["tasks"][0].status is Status.DONE
    assert result["weaknesses"]
    assert (llm.calls, generator.requests) == (0, [])


def test_repeated_attempt_stops_at_the_supervisor() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    result = run("attempt", history=HISTORY, event=HISTORY[0], tasks=plan)
    assert result["status"] == "duplicate"
    assert result["tasks"] == plan
    assert "weaknesses" not in result


def test_nightly_run_moves_missed_tasks_and_prepares_today() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    tuesday = MONDAY + timedelta(days=1)
    result = run(
        "nightly",
        history=HISTORY,
        tasks=plan,
        today=tuesday,
        generator=FakeGenerator(),
    )
    tasks = result["tasks"]
    assert all(t.status is Status.MISSED for t in tasks if t.date == MONDAY)
    assert any(t.moved_from == MONDAY for t in tasks)
    assert all(t.content_id for t in tasks if t.date == tuesday and t.is_active)


def test_goal_change_replans_from_tomorrow() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    shorter = goal(minutes_per_day=30)
    result = run("goal_change", history=HISTORY, tasks=plan, goal=shorter)
    tuesday = [t for t in result["tasks"] if t.date == MONDAY + timedelta(days=1)]
    assert sum(t.minutes for t in tuesday) <= 30
