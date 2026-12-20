import time
from datetime import timedelta
from itertools import pairwise

import pytest
from helpers import MONDAY, answers, attempt, goal

from app.modules.planner.planner import TaskType, build_plan

ALL_SKILLS = [
    attempt("reading", 6.0),
    attempt("listening", 6.0),
    attempt("writing", 6.0),
    attempt("speaking", 6.0),
]


def test_every_study_day_has_tasks_and_days_off_do_not() -> None:
    target = goal(days_off=frozenset({6}))
    days = {t.date for t in build_plan(target, ALL_SKILLS, MONDAY)}
    length = (target.exam_date - MONDAY).days
    expected = {MONDAY + timedelta(days=n) for n in range(length)}
    assert days == {d for d in expected if d.weekday() != 6}


@pytest.mark.parametrize("minutes", [15, 30, 90, 240])
def test_daily_limit_and_lighter_final_week(minutes: int) -> None:
    target = goal(minutes_per_day=minutes)
    totals: dict = {}
    for task in build_plan(target, ALL_SKILLS, MONDAY):
        totals[task.date] = totals.get(task.date, 0) + task.minutes
    for day, total in totals.items():
        final = (target.exam_date - day).days <= 7
        assert total <= minutes * (0.7 if final else 1)


def test_plan_mixes_practice_and_review() -> None:
    for minutes in (15, 90):
        plan = build_plan(goal(minutes_per_day=minutes), ALL_SKILLS, MONDAY)
        assert {t.task_type for t in plan} == {TaskType.PRACTICE, TaskType.REVIEW}


def test_bigger_weakness_gets_more_practice() -> None:
    criteria = {"tr": 6.5, "cc": 4.5, "lr": 6.5, "gra": 6.5}
    plan = build_plan(goal(), [attempt("writing", 6.0, criteria=criteria)], MONDAY)
    ids = [t.sub_skill.id for t in plan]
    assert ids.count("writing.cc") > 2 * ids.count("writing.tr")


def test_skill_at_target_gets_light_review_every_third_day() -> None:
    plan = build_plan(goal(), [*ALL_SKILLS[1:], attempt("reading", 8.0)], MONDAY)
    reading = [t for t in plan if t.skill == "reading"]
    assert reading
    assert {t.task_type for t in reading} == {TaskType.REVIEW}
    for first, second in pairwise(reading):
        assert (second.date - first.date).days >= 3


def test_no_new_question_types_in_final_week() -> None:
    start = goal().exam_date - timedelta(days=7)
    plan = build_plan(goal(), [attempt("reading", 6.0)], start)
    reading = {t.sub_skill.id for t in plan if t.skill == "reading"}
    assert reading == {"reading.tfng"}
    assert not any(t.skill == "listening" for t in plan)


def test_time_pressure_makes_only_the_next_practice_timed() -> None:
    slow = attempt("reading", 6.0, items=answers("reading.tfng", "10", time_sec=150.0))
    plan = build_plan(goal(), [slow], MONDAY)
    reading = [t for t in plan if t.skill == "reading" and t.task_type is TaskType.PRACTICE]
    assert [t.settings["timed"] for t in reading[:3]] == [True, False, False]


def test_reasons_show_bands_in_half_steps() -> None:
    events = [attempt("writing", 5.0), attempt("writing", 6.0)]  # estimate 5.3
    plan = build_plan(goal(), events, MONDAY)
    reason = next(t.reason for t in plan if t.skill == "writing")
    assert "estimated band 5.5, target 7.0" in reason


def test_no_days_left_gives_empty_plan() -> None:
    assert build_plan(goal(), ALL_SKILLS, goal().exam_date) == []


def test_year_long_plan_is_quick() -> None:
    """NFR-02: re-planning within 60 s. A year at 240 minutes a day has 4,000+ tasks."""
    start = time.perf_counter()
    plan = build_plan(
        goal(exam_date=MONDAY + timedelta(days=365), minutes_per_day=240), ALL_SKILLS, MONDAY
    )
    assert len(plan) > 4000
    assert time.perf_counter() - start < 5
