"""Planner: fill the days before the exam with practice and spaced review."""

from bisect import bisect_left, insort
from collections import defaultdict
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from enum import StrEnum
from typing import Any
from uuid import uuid4

from app.modules.planner.diagnosis import (
    Cause,
    Goal,
    Weakness,
    diagnose,
    is_at_target,
)
from app.modules.planner.events import AttemptEvent
from app.modules.planner.learner_model import (
    LearnerModel,
    build_learner_model,
    round_band,
)
from app.modules.planner.params import PARAMS, PlannerParams
from app.modules.planner.taxonomy import (
    CRITERION_SKILLS,
    SKILLS,
    SUB_SKILLS,
    SubSkill,
)


class TaskType(StrEnum):
    DIAGNOSTIC = "diagnostic"
    PRACTICE = "practice"
    DRILL = "drill"
    REVIEW = "review"


class Status(StrEnum):
    PENDING = "pending"
    DONE = "done"
    MISSED = "missed"
    DROPPED = "dropped"


def new_task_id() -> str:
    return f"t_{uuid4().hex}"


@dataclass(frozen=True)
class Task:
    """One row of plan_tasks."""

    date: date
    task_type: TaskType
    sub_skill: SubSkill
    minutes: int
    priority: float
    reason: str
    settings: dict[str, Any] = field(default_factory=dict)
    status: Status = Status.PENDING
    moved_from: date | None = None
    content_id: str | None = None  # set by the content agent
    id: str = field(default_factory=new_task_id)

    @property
    def skill(self) -> str:
        return self.sub_skill.skill

    @property
    def is_active(self) -> bool:
        return self.status in (Status.PENDING, Status.DONE)


CAUSE_TEXT = {
    Cause.QUESTION_TYPE_GAP: "the technique for this task needs work",
    Cause.TIME_PRESSURE: "you are running slower than exam pace",
    Cause.CARELESS_ERROR: "you know this, but slip on easier questions",
    Cause.LANGUAGE_LEVEL: "general language level, not just this task",
}


def _title(sub: SubSkill) -> str:
    return f"{sub.skill.capitalize()} - {sub.name}"


def weakness_reason(weakness: Weakness) -> str:
    title = _title(weakness.sub_skill)
    if weakness.band is None:
        return f"{title}: no results yet, so this will show us your level."
    band = round_band(weakness.band)
    if band >= weakness.target:
        text = f"{title}: nearly at your target band of {weakness.target:.1f}."
    else:
        text = f"{title}: estimated band {band:.1f}, target {weakness.target:.1f}."
    if weakness.cause:
        text += f" Likely cause: {CAUSE_TEXT[weakness.cause]}."
    return text


class TaskIndex:
    """Active tasks looked up by day, sub-skill and skill.

    The scheduler adds tasks day by day, so lookups must not rescan the whole
    plan; otherwise a year-long plan takes minutes instead of seconds.
    """

    def __init__(self, tasks: Iterable[Task] = ()) -> None:
        self.by_day: dict[date, list[Task]] = defaultdict(list)
        self.by_skill: dict[str, list[Task]] = defaultdict(list)
        self.sub_dates: dict[str, list[date]] = defaultdict(list)  # sorted
        self.last_practised: dict[str, date] = {}  # not counting the starting test
        self.reviews: dict[str, int] = defaultdict(int)
        for task in sorted(tasks, key=lambda t: t.date):
            self.add(task)

    def add(self, task: Task) -> None:
        if not task.is_active:
            return
        sub = task.sub_skill.id
        self.by_day[task.date].append(task)
        self.by_skill[task.skill].append(task)
        insort(self.sub_dates[sub], task.date)
        if task.task_type is not TaskType.DIAGNOSTIC:
            self.last_practised[sub] = max(task.date, self.last_practised.get(sub, task.date))
            self.reviews[sub] += task.task_type is TaskType.REVIEW

    def count(self, sub: str, start: date, end: date) -> int:
        """Active tasks of a sub-skill from start up to, not including, end."""
        dates = self.sub_dates.get(sub, [])
        return bisect_left(dates, end) - bisect_left(dates, start)

    def has_before(self, sub: str, day: date) -> bool:
        dates = self.sub_dates.get(sub, [])
        return bool(dates) and dates[0] < day


class Scheduler:
    """The scheduling rules for one student at one moment."""

    def __init__(
        self,
        goal: Goal,
        events: Sequence[AttemptEvent],
        params: PlannerParams = PARAMS,
    ) -> None:
        self.goal = goal
        self.params = params
        self.rules = params.planning
        self.model: LearnerModel = build_learner_model(events, params.mastery)
        self.weaknesses = diagnose(self.model, goal, events, params)

    # --- days ---

    def is_study_day(self, day: date) -> bool:
        return day < self.goal.exam_date and day.weekday() not in self.goal.days_off

    def study_days(self, first: date) -> Iterator[date]:
        for offset in range((self.goal.exam_date - first).days):
            day = first + timedelta(days=offset)
            if self.is_study_day(day):
                yield day

    def is_final_stretch(self, day: date) -> bool:
        return (self.goal.exam_date - day).days <= self.rules.final_days

    def capacity(self, day: date) -> int:
        """Minutes that may be planned on a day."""
        if not self.is_study_day(day):
            return 0
        if self.is_final_stretch(day):
            return int(self.goal.minutes_per_day * self.rules.final_load)
        return self.goal.minutes_per_day

    def free_minutes(self, day: date, tasks: Sequence[Task] | TaskIndex) -> int:
        index = tasks if isinstance(tasks, TaskIndex) else TaskIndex(tasks)
        return self.capacity(day) - sum(t.minutes for t in index.by_day.get(day, []))

    def study_days_between(self, first: date, last: date, enough: int) -> int:
        """Study days after first, up to and including last; stops counting at enough."""
        count = 0
        day = first
        while day < last and count < enough:
            day += timedelta(days=1)
            count += self.is_study_day(day)
        return count

    # --- rules about what may go on a day ---

    def is_allowed(self, sub: SubSkill, day: date, tasks: Sequence[Task] | TaskIndex) -> bool:
        """No new question types in the final days before the exam."""
        if not self.is_final_stretch(day) or sub.skill in CRITERION_SKILLS:
            return True
        if sub.id in self.model.mastery:
            return True
        index = tasks if isinstance(tasks, TaskIndex) else TaskIndex(tasks)
        return index.has_before(sub.id, day)

    def task_allowed(self, task: Task, day: date, tasks: Sequence[Task] | TaskIndex) -> bool:
        """The starting test may cover any question type, even in the final days."""
        return task.task_type is TaskType.DIAGNOSTIC or self.is_allowed(task.sub_skill, day, tasks)

    def is_light_review_spaced(
        self, skill: str, day: date, tasks: Sequence[Task] | TaskIndex
    ) -> bool:
        """Skills at target appear at most once every few study days."""
        index = tasks if isinstance(tasks, TaskIndex) else TaskIndex(tasks)
        enough = self.rules.light_review_every_study_days
        for task in index.by_skill.get(skill, []):
            first, last = sorted((task.date, day))
            if self.study_days_between(first, last, enough) < enough:
                return False
        return True

    # --- building tasks ---

    def settings(self, sub: SubSkill, minutes: int) -> dict[str, Any]:
        """What to ask the skill module for. The content agent adds a topic."""
        mastery = self.model.mastery.get(sub.id, self.params.mastery.initial_mastery)
        settings: dict[str, Any] = {
            # Slightly harder than the current level.
            "difficulty": round(min(0.9, max(0.2, mastery + 0.1)), 1),
            "timed": False,
        }
        pace = self.params.diagnosis.seconds_per_question.get(sub.skill)
        if pace:
            settings["question_count"] = minutes * 60 // pace
        return settings

    def weakness_task(
        self, weakness: Weakness, day: date, task_type: TaskType, minutes: int
    ) -> Task:
        sub = weakness.sub_skill
        reason = weakness_reason(weakness)
        if task_type is TaskType.REVIEW:
            reason = f"Spaced review so you do not forget. {reason}"
        return Task(
            date=day,
            task_type=task_type,
            sub_skill=sub,
            minutes=minutes,
            priority=weakness.priority,
            reason=reason,
            settings=self.settings(sub, minutes),
        )

    def _light_review(self, day: date, index: TaskIndex) -> Task | None:
        """A short review for the skill at target that has waited longest."""
        choices = []
        for skill in self.model.skill_bands:
            if not is_at_target(self.model, self.goal, skill):
                continue
            if not self.is_light_review_spaced(skill, day, index):
                continue
            subs = [
                s for s in SUB_SKILLS.values() if s.skill == skill and s.id in self.model.mastery
            ]
            weakest = min(subs, key=lambda s: self.model.mastery[s.id])
            seen = [t.date for t in index.by_skill.get(skill, [])]
            choices.append((max(seen, default=date.min), skill, weakest))
        if not choices:
            return None
        _, skill, sub = min(choices, key=lambda choice: choice[:2])
        return Task(
            date=day,
            task_type=TaskType.REVIEW,
            sub_skill=sub,
            minutes=self.rules.review_minutes,
            priority=0.0,
            reason=f"{skill.capitalize()} is at your target. A light review keeps it there.",
            settings=self.settings(sub, self.rules.review_minutes),
        )

    def _spaced_review(self, day: date, index: TaskIndex) -> Task | None:
        """A review of the weak sub-skill that is most overdue."""
        best: tuple[float, Weakness] | None = None
        for weakness in self.weaknesses:
            sub = weakness.sub_skill.id
            last = index.last_practised.get(sub)
            if last is None:
                continue
            gaps = self.rules.review_gaps_days
            gap = gaps[min(index.reviews[sub], len(gaps) - 1)]
            overdue = (day - last).days / gap
            if overdue >= 1 and (best is None or overdue > best[0]):
                best = (overdue, weakness)
        if best is None:
            return None
        return self.weakness_task(best[1], day, TaskType.REVIEW, self.rules.review_minutes)

    def _next_practice(self, day: date, index: TaskIndex, minutes: int) -> Task | None:
        """The weakness with the best priority after allowing for recent practice."""
        window = day - timedelta(days=self.rules.balance_window_days)
        today = index.by_day.get(day, [])
        best: tuple[float, Weakness] | None = None
        for weakness in self.weaknesses:
            sub = weakness.sub_skill
            if any(t.sub_skill.id == sub.id for t in today):
                continue
            if not self.is_allowed(sub, day, index):
                continue
            recent = index.count(sub.id, window, day)
            same_skill = sum(t.skill == sub.skill for t in today)
            score = weakness.priority / (1 + recent) / (1 + same_skill)
            if best is None or score > best[0]:
                best = (score, weakness)
        if best is None:
            return None
        length = min(self.rules.session_minutes[best[1].sub_skill.skill], minutes)
        return self.weakness_task(best[1], day, TaskType.PRACTICE, length)

    def fill(self, first_day: date, kept: Sequence[Task] = ()) -> list[Task]:
        """Return kept plus new tasks on every study day from first_day."""
        rules = self.rules
        later_by_day: dict[date, list[Task]] = defaultdict(list)
        for task in kept:
            if task.date >= first_day:
                later_by_day[task.date].append(task)
        tasks = [t for t in kept if t.date < first_day]
        index = TaskIndex(tasks)

        def add(task: Task) -> None:
            tasks.append(task)
            index.add(task)

        for number, day in enumerate(self.study_days(first_day)):
            for task in later_by_day.pop(day, []):
                if task.status is not Status.PENDING or self.task_allowed(task, day, index):
                    add(task)
            free = self.free_minutes(day, index)

            # On very short days a review would leave no time for practice, so
            # it only gets every third day.
            review_fits = free >= rules.review_minutes + rules.min_task_minutes
            review_turn = not self.weaknesses or number % 3 == 2
            if free >= rules.review_minutes and (review_fits or review_turn):
                review = self._light_review(day, index) or self._spaced_review(day, index)
                if review:
                    add(review)
                    free -= review.minutes

            while free >= rules.min_task_minutes:
                practice = self._next_practice(day, index, free)
                if practice is None:
                    break
                add(practice)
                free -= practice.minutes

        # Finished tasks on days that are not planned (e.g. a new day off) are kept.
        tasks += [
            t
            for day_tasks in later_by_day.values()
            for t in day_tasks
            if t.status is not Status.PENDING
        ]
        return self._with_timed_mode(tasks, first_day)

    def _with_timed_mode(self, tasks: list[Task], first_day: date) -> list[Task]:
        """If time pressure is the cause, the skill's next practice is timed."""
        tasks = sorted(tasks, key=lambda t: t.date)
        skills = {w.sub_skill.skill for w in self.weaknesses if w.cause is Cause.TIME_PRESSURE}
        for index, task in enumerate(tasks):
            if (
                task.skill in skills
                and task.date >= first_day
                and task.status is Status.PENDING
                and task.task_type is not TaskType.REVIEW
            ):
                tasks[index] = replace(task, settings={**task.settings, "timed": True})
                skills.remove(task.skill)
        return tasks


def build_plan(
    goal: Goal,
    events: Sequence[AttemptEvent],
    first_day: date,
    params: PlannerParams = PARAMS,
) -> list[Task]:
    """Create a new plan from first_day until the day before the exam."""
    return Scheduler(goal, events, params).fill(first_day)


def diagnostic_sub_skill(skill: str) -> SubSkill:
    """Stands in for a skill's starting test, which mixes question types."""
    return next(s for s in SUB_SKILLS.values() if s.skill == skill)


def build_first_plan(
    goal: Goal,
    events: Sequence[AttemptEvent],
    today: date,
    params: PlannerParams = PARAMS,
) -> list[Task]:
    """A new student's plan: the starting test first, then practice.

    The test is split across days when the daily limit is short.
    """
    scheduler = Scheduler(goal, events, params)
    tested = {e.skill for e in events}
    tasks: list[Task] = []
    for skill in SKILLS:
        if skill in tested:
            continue
        wanted = params.planning.diagnostic_minutes[skill]
        for day in scheduler.study_days(today):
            minutes = min(wanted, scheduler.capacity(day))
            if scheduler.free_minutes(day, tasks) >= minutes:
                break
        else:
            continue
        tasks.append(
            Task(
                date=day,
                task_type=TaskType.DIAGNOSTIC,
                sub_skill=diagnostic_sub_skill(skill),
                minutes=minutes,
                priority=1.0,
                reason=f"Part of your starting test: a short {skill.capitalize()} "
                "section, so your plan can be built around your real level.",
                settings={"diagnostic": True},
            )
        )
    return scheduler.fill(today, tasks)
