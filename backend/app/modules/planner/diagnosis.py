"""Diagnosis: rank a student's weaknesses and label the likely cause."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.modules.planner.events import AttemptEvent, AttemptItem
from app.modules.planner.learner_model import MAX_BAND, LearnerModel, round_band
from app.modules.planner.params import PARAMS, PlannerParams
from app.modules.planner.taxonomy import CRITERION_SKILLS, SUB_SKILLS, SubSkill


class Cause(StrEnum):
    QUESTION_TYPE_GAP = "question_type_gap"
    TIME_PRESSURE = "time_pressure"
    CARELESS_ERROR = "careless_error"
    LANGUAGE_LEVEL = "language_level"


# Criteria that measure language itself; the others measure technique.
LANGUAGE_CRITERIA = frozenset({"lr", "gra", "pr"})


@dataclass(frozen=True)
class Goal:
    target_overall: float
    exam_date: date
    minutes_per_day: int
    days_off: frozenset[int] = frozenset()  # 0 = Monday ... 6 = Sunday
    skill_targets: dict[str, float] | None = None
    module_type: str = "academic"

    def target(self, skill: str) -> float:
        """The skill's own target, or the overall target if none was set."""
        return (self.skill_targets or {}).get(skill, self.target_overall)


@dataclass(frozen=True)
class Weakness:
    sub_skill: SubSkill
    priority: float
    cause: Cause | None  # None when there is not enough evidence
    mastery: float
    band: float | None  # None when the skill has not been attempted
    target: float


def is_at_target(model: LearnerModel, goal: Goal, skill: str) -> bool:
    band = model.skill_bands.get(skill)
    return band is not None and round_band(band) >= goal.target(skill)


def diagnose(
    model: LearnerModel,
    goal: Goal,
    events: Sequence[AttemptEvent],
    params: PlannerParams = PARAMS,
) -> list[Weakness]:
    """Return every sub-skill still below target, most important first.

    priority = gap to target x weight x (1 - mastery)
    """
    weaknesses = []
    for sub in SUB_SKILLS.values():
        if is_at_target(model, goal, sub.skill):
            continue
        target = goal.target(sub.skill)
        band = model.criterion_bands.get(sub.id, model.skill_bands.get(sub.skill))
        if band is None:
            # Never attempted: assume an average level, and always leave some gap.
            gap = max(0.5, target - params.mastery.initial_mastery * MAX_BAND)
        else:
            gap = target - band
        mastery = model.mastery.get(sub.id, params.mastery.initial_mastery)
        priority = gap * sub.weight * (1 - mastery)
        if priority > 0:
            cause = find_cause(sub, events, params)
            weaknesses.append(Weakness(sub, priority, cause, mastery, band, target))
    return sorted(weaknesses, key=lambda w: (-w.priority, w.sub_skill.id))


def _accuracy(items: Sequence[AttemptItem]) -> float:
    return sum(item.correct for item in items) / len(items)


def find_cause(
    sub: SubSkill, events: Sequence[AttemptEvent], params: PlannerParams = PARAMS
) -> Cause | None:
    """Label the likely cause from the latest sessions of the skill."""
    rules = params.diagnosis
    sessions = sorted((e for e in events if e.skill == sub.skill), key=lambda e: e.completed_at)[
        -rules.recent_sessions :
    ]
    if not sessions:
        return None

    if sub.skill in CRITERION_SKILLS:
        code = sub.id.split(".", 1)[1]
        if code in LANGUAGE_CRITERIA:
            return Cause.LANGUAGE_LEVEL
        return Cause.QUESTION_TYPE_GAP

    by_type: dict[str, list[AttemptItem]] = {}
    for session in sessions:
        for item in session.items:
            by_type.setdefault(item.sub_skill, []).append(item)
    items = by_type.get(sub.id, [])
    wrong = [item for item in items if not item.correct]
    if not wrong:
        return None

    pace = rules.seconds_per_question[sub.skill]
    if sum(i.time_sec for i in items) / len(items) > pace * rules.slow_factor:
        return Cause.TIME_PRESSURE
    if len(by_type) > 1 and all(
        _accuracy(group) < rules.low_accuracy for group in by_type.values()
    ):
        return Cause.LANGUAGE_LEVEL
    easy_wrong = sum(item.difficulty <= rules.easy_difficulty for item in wrong)
    if _accuracy(items) >= rules.good_accuracy and easy_wrong * 2 >= len(wrong):
        return Cause.CARELESS_ERROR
    return Cause.QUESTION_TYPE_GAP
