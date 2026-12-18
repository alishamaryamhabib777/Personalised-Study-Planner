"""The planner's agent workflow (LangGraph).

supervisor -> diagnostic agent -> planner or re-planner -> note writer -> content agent

The planning rules are plain Python (diagnosis.py, planner.py, replanner.py), so
they are exact and testable. The LLM only rewords the "why this task" notes.
"""

from datetime import date
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.modules.planner.content import Generator, request_content
from app.modules.planner.diagnosis import Goal, Weakness
from app.modules.planner.events import AttemptEvent
from app.modules.planner.explain import ChatModel, explain_tasks
from app.modules.planner.params import PARAMS, PlannerParams
from app.modules.planner.planner import Scheduler, Task, build_first_plan
from app.modules.planner.replanner import (
    replan_after_attempt,
    replan_after_goal_change,
    replan_after_missed_days,
)

Trigger = Literal["new_plan", "attempt", "nightly", "goal_change"]


class PlannerState(TypedDict, total=False):
    trigger: Trigger
    user_id: str
    goal: Goal
    today: date  # the student's local date
    history: list[AttemptEvent]  # attempts received before this run
    event: AttemptEvent | None  # the new attempt, for the "attempt" trigger
    tasks: list[Task]
    # Written by the graph:
    status: Literal["accepted", "duplicate"]
    weaknesses: list[Weakness]
    content_failed: list[str]


def build_graph(
    llm: ChatModel | None = None,
    generator: Generator | None = None,
    params: PlannerParams = PARAMS,
):
    """Compile the workflow. With no LLM or generator, those steps are skipped."""

    def supervisor(state: PlannerState) -> PlannerState:
        event = state.get("event")
        seen = {e.session_id for e in state.get("history", [])}
        if state["trigger"] == "attempt" and (event is None or event.session_id in seen):
            return {"status": "duplicate"}
        return {"status": "accepted"}

    def after_supervisor(state: PlannerState) -> str:
        return END if state["status"] == "duplicate" else "diagnostic_agent"

    def diagnostic_agent(state: PlannerState) -> PlannerState:
        events = [*state.get("history", [])]
        if state.get("event"):
            events.append(state["event"])
        scheduler = Scheduler(state["goal"], events, params)
        return {"weaknesses": scheduler.weaknesses}

    def route(state: PlannerState) -> str:
        return {
            "new_plan": "planner_agent",
            "goal_change": "replanner_goal",
            "attempt": "replanner_missed",
            "nightly": "replanner_missed",
        }[state["trigger"]]

    def planner_agent(state: PlannerState) -> PlannerState:
        tasks = build_first_plan(state["goal"], state.get("history", []), state["today"], params)
        return {"tasks": tasks}

    def replanner_goal(state: PlannerState) -> PlannerState:
        tasks = replan_after_goal_change(
            state["tasks"], state["goal"], state["history"], state["today"], params
        )
        return {"tasks": tasks}

    def replanner_missed(state: PlannerState) -> PlannerState:
        tasks = replan_after_missed_days(
            state["tasks"], state["goal"], state["history"], state["today"], params
        )
        return {"tasks": tasks}

    def after_missed(state: PlannerState) -> str:
        return "replanner_attempt" if state["trigger"] == "attempt" else "note_writer"

    def replanner_attempt(state: PlannerState) -> PlannerState:
        tasks = replan_after_attempt(
            state["tasks"],
            state["goal"],
            state["history"],
            state["event"],
            state["today"],
            params,
        )
        return {"tasks": tasks}

    def note_writer(state: PlannerState) -> PlannerState:
        return {"tasks": explain_tasks(state["tasks"], state["today"], llm, params)}

    def content_agent(state: PlannerState) -> PlannerState:
        if generator is None:
            return {"content_failed": []}
        tasks, failed = request_content(
            state["tasks"],
            state["today"],
            state["user_id"],
            generator,
            params,
            state["goal"].module_type,
        )
        return {"tasks": tasks, "content_failed": failed}

    graph = StateGraph(PlannerState)
    for node in (
        supervisor,
        diagnostic_agent,
        planner_agent,
        replanner_goal,
        replanner_missed,
        replanner_attempt,
        note_writer,
        content_agent,
    ):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", after_supervisor, ["diagnostic_agent", END])
    graph.add_conditional_edges(
        "diagnostic_agent",
        route,
        ["planner_agent", "replanner_goal", "replanner_missed"],
    )
    graph.add_conditional_edges(
        "replanner_missed", after_missed, ["replanner_attempt", "note_writer"]
    )
    # A new attempt only re-plans: it must be quick, and content is made overnight.
    graph.add_edge("replanner_attempt", END)
    graph.add_edge("replanner_goal", END)
    graph.add_edge("planner_agent", "note_writer")
    graph.add_edge("note_writer", "content_agent")
    graph.add_edge("content_agent", END)
    return graph.compile()
