import random
from collections import Counter
from dataclasses import replace
from datetime import date, timedelta

import pytest
from helpers import MONDAY, answers, attempt, goal

from app.modules.planner.diagnosis import is_at_target
from app.modules.planner.planner import (
    Scheduler,
    Status,
    Task,
    TaskType,
    build_plan,
)
from app.modules.planner.replanner import (
    replan_after_attempt,
    replan_after_goal_change,
    replan_after_missed_days,
)
from app.modules.planner.taxonomy import SKILLS, SUB_SKILLS

TUESDAY = MONDAY + timedelta(days=1)
HISTORY = [attempt(skill, 6.0, MONDAY - timedelta(days=1)) for skill in SKILLS]


def on(tasks: list[Task], day: date) -> list[Task]:
    return [t for t in tasks if t.date == day]


def finish(tasks: list[Task], day: date) -> list[Task]:
    return [replace(t, status=Status.DONE) if t.date == day else t for t in tasks]


def test_at_05_only_tuesday_onwards_changes() -> None:
    plan = finish(build_plan(goal(), HISTORY, MONDAY), MONDAY)
    new = replan_after_attempt(plan, goal(), HISTORY, attempt("writing", 8.0), MONDAY)
    assert on(new, MONDAY) == on(plan, MONDAY)
    assert new != plan


def test_attempted_task_is_marked_done() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    task = plan[0]
    event = attempt(task.skill, 6.0, planned_task_id=task.id)
    new = replan_after_attempt(plan, goal(), HISTORY, event, MONDAY)
    assert next(t for t in new if t.id == task.id).status is Status.DONE
    assert all(t.status is Status.PENDING for t in new if t.id != task.id)


def test_repeated_event_changes_nothing() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    assert replan_after_attempt(plan, goal(), HISTORY, HISTORY[0], MONDAY) == plan


def test_falling_top_weakness_gets_a_drill_next_study_day() -> None:
    target = goal(days_off=frozenset({1}), skill_targets={"reading": 9.0})
    items = answers("reading.tfng", "0000")
    history = [*HISTORY, attempt("reading", 4.0, MONDAY, items=items)]
    plan = build_plan(target, history, MONDAY)
    event = attempt("reading", 4.0, MONDAY, items=items)
    new = replan_after_attempt(plan, target, history, event, MONDAY)
    drills = [t for t in new if t.task_type is TaskType.DRILL]
    assert [(t.sub_skill.id, t.date) for t in drills] == [
        ("reading.tfng", MONDAY + timedelta(days=2))  # Tuesday is off
    ]
    assert 10 <= drills[0].minutes <= 20


def test_rising_top_weakness_gets_no_drill() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    event = attempt("writing", 6.5)
    new = replan_after_attempt(plan, goal(), HISTORY, event, MONDAY)
    assert not any(t.task_type is TaskType.DRILL for t in new)


def test_skill_reaching_target_becomes_light_review() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    history = [*HISTORY, *(attempt("reading", 9.0) for _ in range(2))]
    event = attempt("reading", 9.0)
    new = replan_after_attempt(plan, goal(), history, event, MONDAY)
    future = [t for t in new if t.skill == "reading" and t.date > MONDAY]
    assert {t.task_type for t in future} == {TaskType.REVIEW}


def test_unchanged_tasks_keep_their_id() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    new = replan_after_goal_change(plan, goal(), HISTORY, MONDAY)
    assert [t.id for t in new] == [t.id for t in plan]


def test_goal_change_uses_the_new_limits() -> None:
    plan = build_plan(goal(), HISTORY, MONDAY)
    shorter = goal(minutes_per_day=30, exam_date=date(2027, 3, 1))
    new = replan_after_goal_change(plan, shorter, HISTORY, MONDAY)
    assert on(new, MONDAY) == on(plan, MONDAY)
    assert max(t.date for t in new) < date(2027, 3, 1)
    assert sum(t.minutes for t in on(new, TUESDAY)) <= 30


def make_task(sub_skill: str, day: date, minutes: int, priority: float) -> Task:
    return Task(
        day, TaskType.PRACTICE, SUB_SKILLS[sub_skill], minutes, priority, "reason"
    )


def test_missed_task_moves_to_next_day_with_room() -> None:
    target = goal(minutes_per_day=30)
    missed = make_task("reading.tfng", MONDAY, 20, 0.1)
    full = make_task("writing.cc", TUESDAY, 30, 0.2)
    new = replan_after_missed_days([missed, full], target, HISTORY, TUESDAY)
    assert new[0] == replace(missed, status=Status.MISSED)
    moved = next(t for t in new if t.moved_from)
    assert (moved.date, moved.moved_from) == (TUESDAY + timedelta(days=1), MONDAY)
    assert full in new


@pytest.mark.parametrize(("priority", "is_moved"), [(0.5, True), (0.1, False)])
def test_missed_task_when_every_day_is_full(priority: float, is_moved: bool) -> None:
    target = goal(minutes_per_day=30, exam_date=TUESDAY + timedelta(days=1))
    missed = make_task("reading.tfng", MONDAY, 20, priority)
    other = make_task("writing.cc", TUESDAY, 21, 0.2)  # 70% of 30 minutes
    new = replan_after_missed_days([missed, other], target, HISTORY, TUESDAY)
    assert any(t.moved_from for t in new) is is_moved
    expected = Status.DROPPED if is_moved else Status.PENDING
    assert next(t for t in new if t.id == other.id).status is expected


def test_type_missed_before_final_week_is_not_introduced_in_it() -> None:
    final_day = goal().exam_date - timedelta(days=5)
    day_before = final_day - timedelta(days=1)
    missed = make_task("reading.mcq", day_before, 20, 0.2)
    later = make_task("reading.mcq", final_day + timedelta(days=1), 20, 0.2)
    new = replan_after_missed_days([missed, later], goal(), HISTORY, final_day)
    assert [t.status for t in new] == [Status.MISSED, Status.DROPPED]


def check_rules(scheduler: Scheduler, tasks: list[Task], first_day: date) -> None:
    assert len({t.id for t in tasks}) == len(tasks)
    future = [t for t in tasks if t.date >= first_day and t.status is Status.PENDING]
    minutes: Counter[date] = Counter()
    for task in future:
        minutes[task.date] += task.minutes
        assert scheduler.is_study_day(task.date)
        assert scheduler.is_allowed(task.sub_skill, task.date, tasks)
        assert task.reason
        if is_at_target(scheduler.model, scheduler.goal, task.skill):
            assert task.task_type is TaskType.REVIEW
            others = [t for t in tasks if t.id != task.id]
            assert scheduler.is_light_review_spaced(task.skill, task.date, others)
    for day, total in minutes.items():
        assert total <= scheduler.capacity(day)


@pytest.mark.parametrize("seed", range(40))
def test_rules_hold_for_random_students(seed: int) -> None:
    """Simulate a student day by day who skips days and scores at random."""
    rng = random.Random(seed)
    target = goal(
        target_overall=rng.choice([5.0, 6.5, 8.0]),
        minutes_per_day=rng.choice([15, 25, 60, 90, 240]),
        exam_date=MONDAY + timedelta(days=rng.randint(7, 30)),
        days_off=frozenset(rng.sample(range(7), rng.randint(0, 3))),
    )
    history: list = []
    tasks = build_plan(target, history, MONDAY)
    check_rules(Scheduler(target, history), tasks, MONDAY)

    for offset in range((target.exam_date - MONDAY).days):
        today = MONDAY + timedelta(days=offset)
        past = [t for t in tasks if t.date < today and t.status is not Status.PENDING]
        tasks = replan_after_missed_days(tasks, target, history, today)
        check_rules(Scheduler(target, history), tasks, today)
        assert not any(t.date < today and t.status is Status.PENDING for t in tasks)

        for task in [t for t in on(tasks, today) if t.status is Status.PENDING]:
            if rng.random() < 0.4:
                continue
            changes = {"planned_task_id": task.id}
            if task.skill in ("reading", "listening"):
                results = "".join(rng.choice("01") for _ in range(6))
                seconds = rng.choice([30.0, 150.0])
                changes["items"] = answers(task.sub_skill.id, results, time_sec=seconds)
            band = rng.randint(8, 18) / 2
            event = attempt(task.skill, band, today, **changes)
            tasks = replan_after_attempt(tasks, target, history, event, today)
            history.append(event)
            tomorrow = today + timedelta(days=1)
            check_rules(Scheduler(target, history), tasks, tomorrow)
        # Days already finished were never touched.
        assert all(t in tasks for t in past)
