"""Read and write the planner's data. Converts table rows to planner objects."""

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Attempt, AttemptItem, LearnerGoal, Mastery, PlanTask, StudyPlan, User
from app.modules.planner.diagnosis import Goal
from app.modules.planner.events import AttemptEvent
from app.modules.planner.learner_model import LearnerModel
from app.modules.planner.planner import (
    Status,
    Task,
    TaskType,
    diagnostic_sub_skill,
    new_task_id,
)
from app.modules.planner.taxonomy import SKILLS, SUB_SKILLS

TARGET_COLUMNS = {skill: f"target_{skill}" for skill in SKILLS}


# --- goals ---


def goal_from_row(row: LearnerGoal) -> Goal:
    targets = {
        skill: getattr(row, column)
        for skill, column in TARGET_COLUMNS.items()
        if getattr(row, column) is not None
    }
    return Goal(
        target_overall=row.target_overall,
        exam_date=row.exam_date,
        minutes_per_day=row.minutes_per_day,
        days_off=frozenset(row.days_off),
        skill_targets=targets or None,
        module_type=row.module_type,
    )


def save_goal(db: Session, user_id: str, goal: Goal) -> None:
    row = db.get(LearnerGoal, user_id) or LearnerGoal(user_id=user_id)
    row.module_type = goal.module_type
    row.target_overall = goal.target_overall
    for skill, column in TARGET_COLUMNS.items():
        setattr(row, column, (goal.skill_targets or {}).get(skill))
    row.exam_date = goal.exam_date
    row.minutes_per_day = goal.minutes_per_day
    row.days_off = sorted(goal.days_off)
    db.add(row)


def load_goal(db: Session, user_id: str) -> Goal | None:
    row = db.get(LearnerGoal, user_id)
    return goal_from_row(row) if row else None


# --- attempts ---


def _utc(moment: datetime) -> datetime:
    """SQLite drops time zones, so times are stored in UTC and read back as UTC."""
    if moment.tzinfo is None:
        return moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


def attempt_exists(db: Session, session_id: str) -> bool:
    return db.get(Attempt, session_id) is not None


def save_attempt(db: Session, event: AttemptEvent, planned_task_id: str | None) -> None:
    db.add(
        Attempt(
            session_id=event.session_id,
            user_id=event.user_id,
            skill=event.skill,
            module_type=event.module_type,
            completed_at=_utc(event.completed_at),
            duration_sec=event.duration_sec,
            band=event.band,
            criteria=event.criteria,
            error_tags=list(event.error_tags),
            planned_task_id=planned_task_id,
        )
    )
    db.flush()  # the items refer to the attempt
    db.add_all(
        AttemptItem(
            session_id=event.session_id,
            position=position,
            sub_skill_id=item.sub_skill,
            correct=item.correct,
            time_sec=item.time_sec,
            difficulty=item.difficulty,
        )
        for position, item in enumerate(event.items)
    )


def load_history(db: Session, user_id: str) -> list[AttemptEvent]:
    """Every attempt of one student, oldest first."""
    attempts = db.scalars(
        select(Attempt)
        .where(Attempt.user_id == user_id)
        .order_by(Attempt.completed_at, Attempt.session_id)
    ).all()
    items: dict[str, list[AttemptItem]] = {}
    if attempts:
        rows = db.scalars(
            select(AttemptItem)
            .where(AttemptItem.session_id.in_([a.session_id for a in attempts]))
            .order_by(AttemptItem.position)
        )
        for row in rows:
            items.setdefault(row.session_id, []).append(row)
    return [
        AttemptEvent.model_validate(
            {
                "user_id": a.user_id,
                "session_id": a.session_id,
                "skill": a.skill,
                "module_type": a.module_type,
                "completed_at": _utc(a.completed_at),
                "duration_sec": a.duration_sec,
                "band": a.band,
                "criteria": a.criteria,
                "items": [
                    {
                        "sub_skill": i.sub_skill_id,
                        "correct": i.correct,
                        "time_sec": i.time_sec,
                        "difficulty": i.difficulty,
                    }
                    for i in items.get(a.session_id, [])
                ],
                "error_tags": a.error_tags,
                "planned_task_id": a.planned_task_id,
            }
        )
        for a in attempts
    ]


def save_mastery(db: Session, user_id: str, model: LearnerModel) -> None:
    """Store the current mastery of every sub-skill the student has tried."""
    for sub_skill, value in model.mastery.items():
        row = db.get(Mastery, (user_id, sub_skill)) or Mastery(
            user_id=user_id, sub_skill_id=sub_skill
        )
        row.mastery = value
        row.band_estimate = model.criterion_bands.get(sub_skill)
        row.updated_at = datetime.now(UTC)
        db.add(row)


# --- plans ---


def load_plan(db: Session, user_id: str) -> tuple[StudyPlan | None, list[Task]]:
    """The student's plan and its tasks. The plan row is locked until commit."""
    plan = db.scalars(
        select(StudyPlan).where(StudyPlan.user_id == user_id).with_for_update()
    ).first()
    if plan is None:
        return None, []
    rows = db.scalars(select(PlanTask).where(PlanTask.plan_id == plan.id).order_by(PlanTask.date))
    return plan, [_task_from_row(row) for row in rows]


def save_plan(
    db: Session, user_id: str, plan: StudyPlan | None, tasks: Sequence[Task]
) -> StudyPlan:
    """Store the tasks. Pending tasks that are no longer in the plan are removed."""
    if plan is None:
        plan = StudyPlan(id=f"p_{new_task_id()[2:]}", user_id=user_id)
        db.add(plan)
        db.flush()
    existing = {
        row.id: row for row in db.scalars(select(PlanTask).where(PlanTask.plan_id == plan.id))
    }
    for task in tasks:
        row = existing.pop(task.id, None) or PlanTask(id=task.id, plan_id=plan.id)
        _fill_row(row, task)
        db.add(row)
    for row in existing.values():
        if row.status == Status.PENDING:
            db.delete(row)
    plan.updated_at = datetime.now(UTC)
    return plan


def _fill_row(row: PlanTask, task: Task) -> None:
    row.date = task.date
    row.task_type = task.task_type.value
    row.skill = task.skill
    # The starting test mixes question types, so it has no single sub-skill.
    is_test = task.task_type is TaskType.DIAGNOSTIC
    row.sub_skill_id = None if is_test else task.sub_skill.id
    row.minutes = task.minutes
    row.priority = task.priority
    row.settings = dict(task.settings)
    row.content_item_id = task.content_id
    row.status = task.status.value
    row.reason = task.reason
    row.moved_from = task.moved_from


def _task_from_row(row: PlanTask) -> Task:
    if row.sub_skill_id:
        sub_skill = SUB_SKILLS[row.sub_skill_id]
    else:
        sub_skill = diagnostic_sub_skill(row.skill or "")
    return Task(
        id=row.id,
        date=row.date,
        task_type=TaskType(row.task_type),
        sub_skill=sub_skill,
        minutes=row.minutes,
        priority=row.priority,
        reason=row.reason,
        settings=dict(row.settings),
        status=Status(row.status),
        moved_from=row.moved_from,
        content_id=row.content_item_id,
    )


def get_user(db: Session, user_id: str) -> User | None:
    return db.get(User, user_id)
