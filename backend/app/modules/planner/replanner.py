"""Re-planner: adjust the remaining days. Earlier days are never rearranged.

`today` is always the date in the student's own time zone.
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date, timedelta

from app.modules.planner.diagnosis import Goal, Weakness, is_at_target
from app.modules.planner.events import AttemptEvent
from app.modules.planner.params import PARAMS, PlannerParams
from app.modules.planner.planner import (
    Scheduler,
    Status,
    Task,
    TaskType,
    new_task_id,
)


def replan_after_attempt(
    tasks: Sequence[Task],
    goal: Goal,
    history: Sequence[AttemptEvent],
    event: AttemptEvent,
    today: date,
    params: PlannerParams = PARAMS,
) -> list[Task]:
    """Mark the attempted task done and rebalance from tomorrow.

    `history` holds the attempts received before `event`.
    """
    if any(e.session_id == event.session_id for e in history):
        return list(tasks)

    tasks = [
        replace(t, status=Status.DONE) if t.id == event.planned_task_id else t
        for t in tasks
    ]
    before = Scheduler(goal, history, params)
    after = Scheduler(goal, [*history, event], params)
    drill_for = _fallen_top_weakness(before, after)
    return _rebalance(after, tasks, today + timedelta(days=1), drill_for)


def replan_after_goal_change(
    tasks: Sequence[Task],
    goal: Goal,
    history: Sequence[AttemptEvent],
    today: date,
    params: PlannerParams = PARAMS,
) -> list[Task]:
    """Rebuild everything from tomorrow for the new goal."""
    tomorrow = today + timedelta(days=1)
    kept = [t for t in tasks if not _is_open(t, tomorrow)]
    return _reuse_ids(Scheduler(goal, history, params).fill(tomorrow, kept), tasks)


def replan_after_missed_days(
    tasks: Sequence[Task],
    goal: Goal,
    history: Sequence[AttemptEvent],
    today: date,
    params: PlannerParams = PARAMS,
) -> list[Task]:
    """Mark unfinished tasks before today as missed and move them forward."""
    scheduler = Scheduler(goal, history, params)
    missed = [t for t in tasks if t.status is Status.PENDING and t.date < today]
    missed_ids = {t.id for t in missed}
    plan = [
        replace(t, status=Status.MISSED) if t.id in missed_ids else t for t in tasks
    ]
    for task in sorted(missed, key=lambda t: -t.priority):
        plan = _move(scheduler, task, plan, today)
    plan = _drop_new_types(scheduler, plan, today)
    # A task that was moved and then dropped again never reached the student.
    original_ids = {t.id for t in tasks}
    return [t for t in plan if t.id in original_ids or t.status is not Status.DROPPED]


def _is_open(task: Task, first_day: date) -> bool:
    return task.status is Status.PENDING and task.date >= first_day


def _fallen_top_weakness(before: Scheduler, after: Scheduler) -> Weakness | None:
    """The top weakness, if it is the same as before and its mastery fell."""
    if not before.weaknesses or not after.weaknesses:
        return None
    old, new = before.weaknesses[0], after.weaknesses[0]
    if old.sub_skill.id == new.sub_skill.id and new.mastery < old.mastery:
        return new
    return None


def _rebalance(
    scheduler: Scheduler,
    tasks: Sequence[Task],
    first_day: date,
    drill_for: Weakness | None,
) -> list[Task]:
    """Refill the open days, keeping drills and tasks that were moved there."""
    kept = [
        t
        for t in tasks
        if not _is_open(t, first_day)
        or (
            (t.task_type is TaskType.DRILL or t.moved_from)
            and not is_at_target(scheduler.model, scheduler.goal, t.skill)
        )
    ]
    if drill_for:
        kept = _add_drill(scheduler, drill_for, kept, first_day)
    return _reuse_ids(scheduler.fill(first_day, kept), tasks)


def _add_drill(
    scheduler: Scheduler, weakness: Weakness, tasks: list[Task], first_day: date
) -> list[Task]:
    day = next(scheduler.study_days(first_day), None)
    if day is None:
        return tasks
    # The drill replaces anything already kept that day for the same sub-skill.
    tasks = [
        t
        for t in tasks
        if not (
            _is_open(t, first_day)
            and t.date == day
            and t.sub_skill.id == weakness.sub_skill.id
        )
    ]
    minutes = min(scheduler.rules.drill_minutes, scheduler.capacity(day))
    drill = scheduler.weakness_task(weakness, day, TaskType.DRILL, minutes)
    open_that_day = sorted(
        (t for t in tasks if _is_open(t, first_day) and t.date == day),
        key=lambda t: t.priority,
    )
    while open_that_day and scheduler.free_minutes(day, tasks) < minutes:
        tasks.remove(open_that_day.pop(0))
    if scheduler.free_minutes(day, tasks) < minutes:
        return tasks
    return [*tasks, drill]


def _move(
    scheduler: Scheduler, task: Task, plan: list[Task], today: date
) -> list[Task]:
    """Move a missed task to the next day with room.

    If no day has room, make room on the first suitable day by dropping less
    important tasks. If the missed task is itself the least important, it is
    not moved.
    """
    days = [
        day
        for day in scheduler.study_days(today)
        if _can_hold(scheduler, task, day, plan)
    ]
    for day in days:
        if scheduler.free_minutes(day, plan) >= task.minutes:
            return [*plan, _moved(task, day, task.minutes)]
    if not days:
        return plan

    day = days[0]
    minutes = min(task.minutes, scheduler.capacity(day))
    free = scheduler.free_minutes(day, plan)
    dropped: set[str] = set()
    for other in sorted(plan, key=lambda t: t.priority):
        if free >= minutes or other.priority >= task.priority:
            break
        if other.date == day and other.status is Status.PENDING:
            dropped.add(other.id)
            free += other.minutes
    if free < minutes:
        return plan
    plan = [replace(t, status=Status.DROPPED) if t.id in dropped else t for t in plan]
    return [*plan, _moved(task, day, minutes)]


def _drop_new_types(scheduler: Scheduler, plan: list[Task], today: date) -> list[Task]:
    """Drop final-week tasks whose question type was due earlier but missed."""
    plan = sorted(plan, key=lambda t: t.date)
    for index, task in enumerate(plan):
        if _is_open(task, today) and not scheduler.is_allowed(
            task.sub_skill, task.date, plan
        ):
            plan[index] = replace(task, status=Status.DROPPED)
    return plan


def _can_hold(
    scheduler: Scheduler, task: Task, day: date, plan: Sequence[Task]
) -> bool:
    if is_at_target(scheduler.model, scheduler.goal, task.skill):
        return task.task_type is TaskType.REVIEW and scheduler.is_light_review_spaced(
            task.skill, day, plan
        )
    already_there = any(
        t.date == day and t.is_active and t.sub_skill.id == task.sub_skill.id
        for t in plan
    )
    return not already_there and scheduler.is_allowed(task.sub_skill, day, plan)


def _moved(task: Task, day: date, minutes: int) -> Task:
    return replace(
        task,
        id=new_task_id(),
        date=day,
        minutes=minutes,
        status=Status.PENDING,
        moved_from=task.moved_from or task.date,
    )


def _reuse_ids(new: Sequence[Task], old: Sequence[Task]) -> list[Task]:
    """Give unchanged tasks their old id, so links to them keep working."""
    used = {t.id for t in new}
    ids = {
        (t.date, t.sub_skill.id, t.task_type): t.id
        for t in old
        if t.status is Status.PENDING and t.id not in used
    }
    return [
        replace(t, id=ids.pop((t.date, t.sub_skill.id, t.task_type), t.id))
        if t.status is Status.PENDING
        else t
        for t in new
    ]
