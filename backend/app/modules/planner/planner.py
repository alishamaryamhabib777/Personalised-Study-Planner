"""Planner: fill the days before the exam with practice and spaced review."""

from collections.abc import Iterator, Sequence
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

    def free_minutes(self, day: date, tasks: Sequence[Task]) -> int:
        used = sum(t.minutes for t in tasks if t.date == day and t.is_active)
        return self.capacity(day) - used

    # --- rules about what may go on a day ---

    def is_allowed(self, sub: SubSkill, day: date, tasks: Sequence[Task]) -> bool:
        """No new question types in the final days before the exam."""
        if not self.is_final_stretch(day) or sub.skill in CRITERION_SKILLS:
            return True
        return sub.id in self.model.mastery or any(
            t.sub_skill.id == sub.id and t.is_active and t.date < day for t in tasks
        )

    def task_allowed(self, task: Task, day: date, tasks: Sequence[Task]) -> bool:
        """The starting test may cover any question type, even in the final days."""
        return task.task_type is TaskType.DIAGNOSTIC or self.is_allowed(
            task.sub_skill, day, tasks
        )

    def is_light_review_spaced(
        self, skill: str, day: date, tasks: Sequence[Task]
    ) -> bool:
        """Skills at target appear at most once every few study days."""
        for task in tasks:
            if task.skill != skill or not task.is_active:
                continue
            first, last = sorted((task.date, day))
            between = sum(
                self.is_study_day(first + timedelta(days=n))
                for n in range(1, (last - first).days + 1)
            )
            if between < self.rules.light_review_every_study_days:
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

    def _light_review(self, day: date, tasks: Sequence[Task]) -> Task | None:
        """A short review for the skill at target that has waited longest."""
        choices = []
        for skill in self.model.skill_bands:
            if not is_at_target(self.model, self.goal, skill):
                continue
            if not self.is_light_review_spaced(skill, day, tasks):
                continue
            subs = [
                s
                for s in SUB_SKILLS.values()
                if s.skill == skill and s.id in self.model.mastery
            ]
            weakest = min(subs, key=lambda s: self.model.mastery[s.id])
            seen = [t.date for t in tasks if t.skill == skill and t.is_active]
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
            reason=f"{skill.capitalize()} is at your target. A light review keeps it "
            "there.",
            settings=self.settings(sub, self.rules.review_minutes),
        )

    def _spaced_review(self, day: date, tasks: Sequence[Task]) -> Task | None:
        """A review of the weak sub-skill that is most overdue."""
        best: tuple[float, Weakness] | None = None
        for weakness in self.weaknesses:
            own = [
                t
                for t in tasks
                if t.sub_skill.id == weakness.sub_skill.id
                and t.is_active
                and t.task_type is not TaskType.DIAGNOSTIC
            ]
            if not own:
                continue
            reviews = sum(t.task_type is TaskType.REVIEW for t in own)
            gaps = self.rules.review_gaps_days
            gap = gaps[min(reviews, len(gaps) - 1)]
            overdue = (day - max(t.date for t in own)).days / gap
            if overdue >= 1 and (best is None or overdue > best[0]):
                best = (overdue, weakness)
        if best is None:
            return None
        return self.weakness_task(
            best[1], day, TaskType.REVIEW, self.rules.review_minutes
        )

    def _next_practice(
        self, day: date, tasks: Sequence[Task], minutes: int
    ) -> Task | None:
        """The weakness with the best priority after allowing for recent practice."""
        window = day - timedelta(days=self.rules.balance_window_days)
        today = [t for t in tasks if t.date == day and t.is_active]
        best: tuple[float, Weakness] | None = None
        for weakness in self.weaknesses:
            sub = weakness.sub_skill
            if any(t.sub_skill.id == sub.id for t in today):
                continue
            if not self.is_allowed(sub, day, tasks):
                continue
            recent = sum(
                t.sub_skill.id == sub.id and t.is_active and window <= t.date < day
                for t in tasks
            )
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
        tasks = list(kept)
        later = [t for t in tasks if t.date >= first_day]
        tasks = [t for t in tasks if t.date < first_day]
        for number, day in enumerate(self.study_days(first_day)):
            tasks += [
                t
                for t in later
                if t.date == day
                and (t.status is not Status.PENDING or self.task_allowed(t, day, tasks))
            ]
            free = self.free_minutes(day, tasks)

            # On very short days a review would leave no time for practice, so
            # it only gets every third day.
            review_fits = free >= rules.review_minutes + rules.min_task_minutes
            review_turn = not self.weaknesses or number % 3 == 2
            if free >= rules.review_minutes and (review_fits or review_turn):
                review = self._light_review(day, tasks) or self._spaced_review(
                    day, tasks
                )
                if review:
                    tasks.append(review)
                    free -= review.minutes

            while free >= rules.min_task_minutes:
                practice = self._next_practice(day, tasks, free)
                if practice is None:
                    break
                tasks.append(practice)
                free -= practice.minutes

        placed = {t.id for t in tasks}
        tasks += [
            t for t in later if t.id not in placed and t.status is not Status.PENDING
        ]
        return self._with_timed_mode(tasks, first_day)

    def _with_timed_mode(self, tasks: list[Task], first_day: date) -> list[Task]:
        """If time pressure is the cause, the skill's next practice is timed."""
        tasks = sorted(tasks, key=lambda t: t.date)
        skills = {
            w.sub_skill.skill for w in self.weaknesses if w.cause is Cause.TIME_PRESSURE
        }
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
