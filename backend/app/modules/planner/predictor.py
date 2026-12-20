"""Score predictor: the chance of reaching the target band by the exam date (FR-30).

A simple model that can be explained, not a trained one:
- each skill starts at the learner model's current estimate,
- moves at the student's own rate of improvement, pulled towards a modest
  default when there are few attempts,
- with uncertainty that grows with the time left.
The overall chance comes from simulating the four skills together.

The numbers in config/planner.json are assumptions. Check them against the
pilot's results before trusting the percentages.
"""

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from statistics import NormalDist
from typing import Any

from app.modules.planner.diagnosis import Goal
from app.modules.planner.events import AttemptEvent
from app.modules.planner.learner_model import (
    MAX_BAND,
    build_learner_model,
    overall_band,
    round_band,
)
from app.modules.planner.params import PARAMS, PlannerParams, PredictionParams
from app.modules.planner.taxonomy import SKILLS

# A band rounds up from .25 below it (round_band), so 6.75 already counts as 7.0.
ROUNDING = 0.25


@dataclass(frozen=True)
class SkillForecast:
    current: float  # unrounded estimate today
    projected: float  # unrounded estimate on the exam date
    sd: float
    target: float
    chance: float


@dataclass(frozen=True)
class Forecast:
    chance: float | None  # None when there is not enough data
    reason: str | None  # why there is no chance yet
    skills: dict[str, SkillForecast]


def improvement_per_week(
    points: Sequence[tuple[float, float]], rules: PredictionParams
) -> tuple[float, float]:
    """(Bands gained per week, spread of the attempts around the trend).

    points are (days since the first attempt, band).
    """
    prior = rules.prior_gain_per_week
    days = [x for x, _ in points]
    if (
        len(points) < rules.min_attempts_for_trend
        or max(days) - min(days) < rules.min_days_for_trend
    ):
        return prior, 0.0
    n = len(points)
    mean_x = sum(days) / n
    mean_y = sum(y for _, y in points) / n
    sxx = sum((x - mean_x) ** 2 for x in days)
    per_day = sum((x - mean_x) * (y - mean_y) for x, y in points) / sxx
    residuals = [y - (mean_y + per_day * (x - mean_x)) for x, y in points]
    spread = math.sqrt(sum(e * e for e in residuals) / (n - 2)) if n > 2 else 0.0
    # Few attempts say little about a trend, so lean on the default.
    rate = (n * per_day * 7 + rules.prior_weight * prior) / (n + rules.prior_weight)
    return max(-rules.max_loss_per_week, min(rules.max_gain_per_week, rate)), spread


def forecast(
    goal: Goal,
    events: Sequence[AttemptEvent],
    today: date,
    params: PlannerParams = PARAMS,
) -> Forecast:
    rules = params.prediction
    if today >= goal.exam_date:
        return Forecast(None, "The exam date has passed.", {})
    model = build_learner_model(events, params.mastery)
    missing = [s for s in SKILLS if s not in model.skill_bands]
    if missing:
        names = ", ".join(s.capitalize() for s in missing)
        return Forecast(
            None, f"Needs at least one attempt in every skill. Still to do: {names}.", {}
        )

    weeks = (goal.exam_date - today).days / 7
    first = min(e.completed_at for e in events)
    skills = {}
    for skill in SKILLS:
        points = [
            ((e.completed_at - first).total_seconds() / 86_400, e.band)
            for e in events
            if e.skill == skill
        ]
        rate, spread = improvement_per_week(points, rules)
        change = max(-rules.max_total_change, min(rules.max_total_change, rate * weeks))
        current = model.skill_bands[skill]
        projected = max(0.0, min(MAX_BAND, current + change))
        sd = math.sqrt(
            rules.measurement_sd**2
            + spread**2 / len(points)
            + rules.drift_sd_per_sqrt_week**2 * weeks
        )
        target = goal.target(skill)
        chance = 1 - NormalDist(projected, sd).cdf(target - ROUNDING)
        skills[skill] = SkillForecast(current, projected, sd, target, chance)
    return Forecast(_overall_chance(skills, goal.target_overall, rules), None, skills)


def _overall_chance(
    skills: dict[str, SkillForecast], target: float, rules: PredictionParams
) -> float:
    """Share of simulated exam days on which the overall band reaches the target.

    The four skills share part of their luck (skill_correlation), as a good or
    bad exam day tends to affect all of them. Fixed seed: same data, same answer.
    """
    rng = random.Random(0)
    shared = math.sqrt(rules.skill_correlation)
    own = math.sqrt(1 - rules.skill_correlation)
    hits = 0
    for _ in range(rules.simulations):
        common = rng.gauss(0, 1)
        bands = []
        for skill in SKILLS:
            f = skills[skill]
            value = f.projected + f.sd * (shared * common + own * rng.gauss(0, 1))
            bands.append(max(0.0, min(MAX_BAND, round_band(value))))
        hits += overall_band(bands) >= target
    return hits / rules.simulations


def chance_text(chance: float) -> str:
    """Rounded to 5%, so it does not look more exact than it is."""
    if chance >= 0.95:
        return "over 95%"
    if chance <= 0.05:
        return "under 5%"
    return f"about {round(chance * 20) * 5}%"


def chance_label(chance: float) -> str:
    if chance >= 0.7:
        return "likely"
    if chance >= 0.3:
        return "possible"
    return "unlikely"


def forecast_json(result: Forecast) -> dict[str, Any]:
    """The prediction part of GET /api/progress."""
    if result.chance is None:
        return {"available": False, "reason": result.reason}
    below = {s: f for s, f in result.skills.items() if round_band(f.projected) < f.target}
    return {
        "available": True,
        "chance": round(result.chance, 2),
        "chance_text": chance_text(result.chance),
        "label": chance_label(result.chance),
        "skills": {
            skill: {
                "current": round_band(f.current),
                "projected": round_band(f.projected),
                "target": f.target,
                "chance_text": chance_text(f.chance),
            }
            for skill, f in result.skills.items()
        },
        "focus": min(below, key=lambda s: below[s].chance) if below else None,
    }
