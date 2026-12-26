"""M4 endpoints and the overnight command.

Register with:  app.register_blueprint(planner_bp)   (it adds the /api prefix itself)
Overnight run:  flask planner nightly   (run hourly; each student is done once a
day, between 02:00 and 06:00 in their own time zone)
"""

import json
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any, Literal, Self
from zoneinfo import ZoneInfo

import click
from flask import Blueprint, Response, current_app, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.identity import current_user_id
from app.models import LearnerGoal, StudyPlan, User
from app.modules.planner import store
from app.modules.planner.content import FlaskGenerator, Generator
from app.modules.planner.diagnosis import Goal
from app.modules.planner.events import parse_event
from app.modules.planner.explain import ChatModel
from app.modules.planner.graph import PlannerState, build_graph
from app.modules.planner.learner_model import (
    LearnerModel,
    apply_event,
    build_learner_model,
    round_band,
)
from app.modules.planner.planner import Task, TaskType
from app.modules.planner.predictor import forecast, forecast_json
from app.modules.planner.taxonomy import CRITERION_SKILLS, SKILLS

planner_bp = Blueprint("planner", __name__, url_prefix="/api")

MIN_DAYS_TO_EXAM = 7
NIGHTLY_HOURS = range(2, 6)
NOTE = "All bands are practice estimates, not official IELTS results."


# --- setup ---


def init_planner(
    app: Any,
    llm: ChatModel | None = None,
    generator: Generator | None = None,
    clock: Callable[[], datetime] | None = None,
) -> None:
    """Optional: give the planner an LLM, a content generator or a test clock.

    With no generator, the skill modules in the same app are called.
    """
    app.extensions["planner"] = {
        "llm": llm,
        "generator": generator or FlaskGenerator(app),
        "clock": clock or (lambda: datetime.now(UTC)),
    }


def _settings() -> dict[str, Any]:
    if "planner" not in current_app.extensions:
        init_planner(current_app)
    return current_app.extensions["planner"]


def _db() -> Session:
    sqlalchemy: SQLAlchemy = current_app.extensions["sqlalchemy"]
    return sqlalchemy.session


def _local_now(user: User) -> datetime:
    return _settings()["clock"]().astimezone(ZoneInfo(user.timezone))


def _run(state: PlannerState) -> PlannerState:
    settings = _settings()
    return build_graph(settings["llm"], settings["generator"]).invoke(state)


def _error(message: str, status: int, details: Any = None) -> tuple[Response, int]:
    body: dict[str, Any] = {"error": message}
    if details is not None:
        body["details"] = details
    return jsonify(body), status


def _validation_details(error: ValidationError) -> Any:
    return json.loads(error.json(include_url=False, include_context=False, include_input=False))


def _task_json(task: Task) -> dict[str, Any]:
    is_test = task.task_type is TaskType.DIAGNOSTIC
    return {
        "id": task.id,
        "date": task.date.isoformat(),
        "task_type": task.task_type.value,
        "skill": task.skill,
        "sub_skill": None if is_test else task.sub_skill.id,
        "title": f"{task.skill.capitalize()} starting test"
        if is_test
        else f"{task.skill.capitalize()} - {task.sub_skill.name}",
        "minutes": task.minutes,
        "status": task.status.value,
        "reason": task.reason,
        "settings": task.settings,
        "content_id": task.content_id,
        "moved_from": task.moved_from.isoformat() if task.moved_from else None,
    }


# --- POST /api/onboarding ---

Band = Annotated[float, Field(ge=0, le=9, multiple_of=0.5)]


class OnboardingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Only other modules send this; a browser is identified by its login.
    user_id: str | None = None
    module_type: Literal["academic", "general_training"]
    target_overall: Annotated[float, Field(ge=4, le=9, multiple_of=0.5)]
    skill_targets: dict[Literal["reading", "listening", "writing", "speaking"], Band] = Field(
        default_factory=dict
    )
    exam_date: date
    minutes_per_day: Annotated[int, Field(ge=15, le=240)]
    days_off: list[Annotated[int, Field(ge=0, le=6)]] = Field(default_factory=list)

    @model_validator(mode="after")
    def _some_study_days(self) -> Self:
        if len(set(self.days_off)) == 7:
            raise ValueError("at least one day a week must be a study day")
        return self


# current_user_id() answers 401 without a login and 403 for another student's id.
# Calls from other modules in the app name the student in user_id.


@planner_bp.post("/onboarding")
def onboarding() -> tuple[Response, int]:
    """Save the student's goal. A new student gets a plan that starts with the
    starting test; a changed goal re-plans the days from tomorrow."""
    try:
        body = OnboardingRequest.model_validate_json(request.get_data())
    except ValidationError as error:
        return _error("invalid onboarding", 400, _validation_details(error))
    db = _db()
    user = store.get_user(db, current_user_id())
    if user is None:
        return _error("unknown user", 404)
    today = _local_now(user).date()
    if (body.exam_date - today).days < MIN_DAYS_TO_EXAM:
        return _error(f"the exam must be at least {MIN_DAYS_TO_EXAM} days away", 400)

    goal = Goal(
        target_overall=body.target_overall,
        exam_date=body.exam_date,
        minutes_per_day=body.minutes_per_day,
        days_off=frozenset(body.days_off),
        skill_targets=dict(body.skill_targets) or None,
        module_type=body.module_type,
    )
    plan, tasks = store.load_plan(db, user.id)
    store.save_goal(db, user.id, goal)
    state: PlannerState = {
        "trigger": "goal_change" if plan else "new_plan",
        "user_id": user.id,
        "goal": goal,
        "today": today,
        "history": store.load_history(db, user.id),
        "tasks": tasks,
    }
    result = _run(state)
    store.save_plan(db, user.id, plan, result["tasks"])
    db.commit()
    todays = [_task_json(t) for t in result["tasks"] if t.date == today]
    return jsonify(status="planned", today=todays), 200 if plan else 201


@planner_bp.get("/onboarding")
def current_goal() -> tuple[Response, int]:
    """The student's goal, to fill in the form when they change it."""
    db = _db()
    row = db.get(LearnerGoal, current_user_id())
    if row is None:
        return _error("no goal yet", 404)
    goal = store.goal_from_row(row)
    return jsonify(
        module_type=goal.module_type,
        target_overall=goal.target_overall,
        skill_targets=goal.skill_targets or {},
        exam_date=goal.exam_date.isoformat(),
        minutes_per_day=goal.minutes_per_day,
        days_off=sorted(goal.days_off),
    ), 200


# --- POST /api/planner/events ---


@planner_bp.post("/planner/events")
def receive_event() -> tuple[Response, int]:
    """Save an attempt and re-plan. See docs/integration-contract.md."""
    try:
        event = parse_event(request.get_data())
    except ValidationError as error:
        return _error("invalid attempt event", 400, _validation_details(error))
    db = _db()
    user = store.get_user(db, current_user_id())
    if user is None:
        return _error("unknown user", 400)
    if store.attempt_exists(db, event.session_id):
        return jsonify(status="duplicate"), 202

    plan, tasks = store.load_plan(db, user.id)
    # A task id from another student, or one that no longer exists, is ignored.
    task_ids = {t.id for t in tasks}
    task_id = event.planned_task_id if event.planned_task_id in task_ids else None
    history = store.load_history(db, user.id)
    store.save_attempt(db, event, task_id)
    store.save_mastery(db, user.id, build_learner_model([*history, event]))

    goal = store.load_goal(db, user.id)
    if plan is not None and goal is not None:
        state: PlannerState = {
            "trigger": "attempt",
            "user_id": user.id,
            "goal": goal,
            "today": _local_now(user).date(),
            "history": history,
            "event": event.model_copy(update={"planned_task_id": task_id}),
            "tasks": tasks,
        }
        store.save_plan(db, user.id, plan, _run(state)["tasks"])
    db.commit()
    return jsonify(status="accepted"), 202


# --- GET /api/planner/today ---


@planner_bp.get("/planner/today")
def today_tasks() -> tuple[Response, int]:
    """Today's tasks with their "why this task" notes."""
    db = _db()
    user = store.get_user(db, current_user_id())
    if user is None:
        return _error("unknown user", 404)
    today = _local_now(user).date()
    _, tasks = store.load_plan(db, user.id)
    db.commit()  # releases the lock taken by load_plan
    todays = [_task_json(t) for t in tasks if t.date == today and t.is_active]
    return jsonify(date=today.isoformat(), tasks=todays), 200


# --- GET /api/planner/plan ---

MAX_PLAN_DAYS = 62


@planner_bp.get("/planner/plan")
def plan_days() -> tuple[Response, int]:
    """The plan day by day, for the calendar. ?from=YYYY-MM-DD&days=14

    Days off and days without tasks are included, so the calendar has no gaps.
    """
    db = _db()
    user = store.get_user(db, current_user_id())
    if user is None:
        return _error("unknown user", 404)
    today = _local_now(user).date()
    try:
        first = date.fromisoformat(request.args.get("from") or today.isoformat())
        count = int(request.args.get("days", "14"))
    except ValueError:
        return _error("from must be YYYY-MM-DD and days a number", 400)
    if not 1 <= count <= MAX_PLAN_DAYS:
        return _error(f"days must be between 1 and {MAX_PLAN_DAYS}", 400)
    goal = store.load_goal(db, user.id)
    _, tasks = store.load_plan(db, user.id)
    db.commit()  # releases the lock taken by load_plan
    if goal is None:
        return _error("no goal yet", 404)

    days = []
    for offset in range(count):
        day = first + timedelta(days=offset)
        if day >= goal.exam_date:
            break
        days.append(
            {
                "date": day.isoformat(),
                "day_off": day.weekday() in goal.days_off,
                "tasks": [_task_json(t) for t in tasks if t.date == day and t.status != "dropped"],
            }
        )
    return jsonify(
        today=today.isoformat(),
        exam_date=goal.exam_date.isoformat(),
        minutes_per_day=goal.minutes_per_day,
        days=days,
    ), 200


# --- GET /api/progress ---


@planner_bp.get("/progress")
def progress() -> tuple[Response, int]:
    """Band trajectory per skill, criterion breakdown and targets."""
    db = _db()
    user = store.get_user(db, current_user_id())
    if user is None:
        return _error("unknown user", 404)
    goal = store.load_goal(db, user.id)
    zone = ZoneInfo(user.timezone)

    history = sorted(store.load_history(db, user.id), key=lambda e: e.completed_at)
    model = LearnerModel()
    trajectory: dict[str, list[dict[str, Any]]] = {skill: [] for skill in SKILLS}
    for event in history:
        model = apply_event(model, event)
        trajectory[event.skill].append(
            {
                "date": event.completed_at.astimezone(zone).date().isoformat(),
                "band": event.band,
                "estimate": round_band(model.skill_bands[event.skill]),
            }
        )
    criteria = {
        skill: {
            sub_skill.split(".", 1)[1]: round_band(band)
            for sub_skill, band in model.criterion_bands.items()
            if sub_skill.startswith(f"{skill}.")
        }
        for skill in sorted(CRITERION_SKILLS)
    }
    return jsonify(
        note=NOTE,
        overall=model.overall_band(),
        target_overall=goal.target_overall if goal else None,
        targets={s: goal.target(s) for s in SKILLS} if goal else None,
        exam_date=goal.exam_date.isoformat() if goal else None,
        trajectory=trajectory,
        criteria=criteria,
        prediction=forecast_json(forecast(goal, history, _local_now(user).date()))
        if goal
        else {"available": False, "reason": "Set a goal first."},
    ), 200


# --- flask planner nightly ---


def run_nightly(db: Session, user: User, today: date) -> list[str]:
    """Move missed tasks, then reword and generate content for today's tasks.

    Returns the ids of tasks whose content could not be generated.
    """
    goal = store.load_goal(db, user.id)
    plan, tasks = store.load_plan(db, user.id)
    if goal is None or plan is None:
        return []
    state: PlannerState = {
        "trigger": "nightly",
        "user_id": user.id,
        "goal": goal,
        "today": today,
        "history": store.load_history(db, user.id),
        "tasks": tasks,
    }
    result = _run(state)
    store.save_plan(db, user.id, plan, result["tasks"])
    plan.last_nightly_on = today
    db.commit()
    return result.get("content_failed", [])


@planner_bp.cli.command("nightly")
@click.option("--user", "user_id", help="Run for one student now, whatever the time.")
def nightly_command(user_id: str | None) -> None:
    """Prepare today's tasks for students whose night it is."""
    db = _db()
    query = select(User).join(StudyPlan, StudyPlan.user_id == User.id)
    if user_id:
        query = query.where(User.id == user_id)
    errors = 0
    for uid in [user.id for user in db.scalars(query).all()]:
        # One student's error must not stop the run for the students after them.
        try:
            user = db.get(User, uid)
            if user is None:
                continue
            now = _local_now(user)
            plan = db.scalars(select(StudyPlan).where(StudyPlan.user_id == uid)).one()
            due = now.hour in NIGHTLY_HOURS and plan.last_nightly_on != now.date()
            if user_id or due:
                failed = run_nightly(db, user, now.date())
                click.echo(f"{uid}: ready, {len(failed)} without content")
        except Exception:
            db.rollback()
            errors += 1
            current_app.logger.exception("Nightly run failed for %s", uid)
            click.echo(f"{uid}: failed, will retry next hour", err=True)
    if errors:
        # A failed exit marks the Cloud Run execution as failed, so it shows up.
        raise SystemExit(1)


__all__ = ["init_planner", "planner_bp", "run_nightly"]
