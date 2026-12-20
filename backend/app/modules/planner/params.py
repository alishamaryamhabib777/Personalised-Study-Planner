"""Planner settings, loaded from config/planner.json."""

import json
from dataclasses import dataclass
from pathlib import Path

from app.modules.planner.taxonomy import CONFIG_DIR


@dataclass(frozen=True)
class MasteryParams:
    recency_weight: float  # share given to the newest result
    initial_mastery: float  # used before the first result


@dataclass(frozen=True)
class DiagnosisParams:
    recent_sessions: int  # how many sessions of a skill to look at
    seconds_per_question: dict[str, int]  # normal exam pace
    slow_factor: float  # slower than pace x this means time pressure
    low_accuracy: float
    good_accuracy: float
    easy_difficulty: float


@dataclass(frozen=True)
class PlanningParams:
    session_minutes: dict[str, int]
    min_task_minutes: int
    review_minutes: int
    drill_minutes: int
    review_gaps_days: list[int]  # wait before the 1st, 2nd, 3rd... review
    light_review_every_study_days: int  # for skills already at target
    balance_window_days: int  # recent practice counted when choosing what is next
    final_days: int
    final_load: float  # share of the daily limit used in the final days
    diagnostic_minutes: dict[str, int]  # starting test, about 40 minutes in all


@dataclass(frozen=True)
class ContentParams:
    retries: int  # extra tries when a skill module fails
    topics: list[str]


@dataclass(frozen=True)
class ExplainParams:
    max_length: int  # longest "why this task" note the LLM may write


@dataclass(frozen=True)
class PredictionParams:
    min_attempts_for_trend: int  # fewer attempts: assume the default rate of improvement
    min_days_for_trend: int  # attempts closer together than this: same
    prior_gain_per_week: float  # default improvement, in bands per week
    prior_weight: float  # how many attempts the default counts as
    max_gain_per_week: float
    max_loss_per_week: float
    max_total_change: float  # cap on the change projected up to the exam
    measurement_sd: float  # how far a practice band may be from the real one
    drift_sd_per_sqrt_week: float  # extra uncertainty for each week ahead
    skill_correlation: float  # how much the four skills move together, 0-1
    simulations: int


@dataclass(frozen=True)
class PlannerParams:
    mastery: MasteryParams
    diagnosis: DiagnosisParams
    planning: PlanningParams
    content: ContentParams
    explain: ExplainParams
    prediction: PredictionParams


def load_params(path: Path = CONFIG_DIR / "planner.json") -> PlannerParams:
    data = json.loads(path.read_text(encoding="utf-8"))
    return PlannerParams(
        mastery=MasteryParams(**data["mastery"]),
        diagnosis=DiagnosisParams(**data["diagnosis"]),
        planning=PlanningParams(**data["planning"]),
        content=ContentParams(**data["content"]),
        explain=ExplainParams(**data["explain"]),
        prediction=PredictionParams(**data["prediction"]),
    )


PARAMS = load_params()
