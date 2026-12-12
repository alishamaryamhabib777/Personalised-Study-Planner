"""Learner model: mastery per sub-skill and estimated band per skill.

Pure functions with no database or Flask, so the rules can be tested directly.
"""

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass, field

from app.modules.planner.events import AttemptEvent
from app.modules.planner.taxonomy import CONFIG_DIR, SKILLS

MAX_BAND = 9


@dataclass(frozen=True)
class MasteryParams:
    recency_weight: float  # share given to the newest result
    initial_mastery: float  # used before the first result


def load_params() -> MasteryParams:
    text = (CONFIG_DIR / "planner.json").read_text(encoding="utf-8")
    return MasteryParams(**json.loads(text))


DEFAULT_PARAMS = load_params()


@dataclass(frozen=True)
class LearnerModel:
    """One student's state. Bands are unrounded; use round_band() to display them."""

    mastery: dict[str, float] = field(default_factory=dict)
    criterion_bands: dict[str, float] = field(default_factory=dict)
    skill_bands: dict[str, float] = field(default_factory=dict)
    session_ids: frozenset[str] = frozenset()

    def overall_band(self) -> float | None:
        """Overall band, or None until all four skills have an estimate."""
        if any(skill not in self.skill_bands for skill in SKILLS):
            return None
        return overall_band([round_band(self.skill_bands[s]) for s in SKILLS])


def round_band(value: float) -> float:
    """Round to the nearest 0.5; exact .25 and .75 round up."""
    return math.floor(value * 2 + 0.5) / 2


def overall_band(skill_bands: list[float]) -> float:
    if len(skill_bands) != len(SKILLS):
        raise ValueError("overall band needs exactly four skill bands")
    return round_band(sum(skill_bands) / len(skill_bands))


def _blend(old: float, new: float, weight: float) -> float:
    return (1 - weight) * old + weight * new


def apply_event(
    model: LearnerModel, event: AttemptEvent, params: MasteryParams = DEFAULT_PARAMS
) -> LearnerModel:
    """Return the model after one event. A repeated session_id changes nothing."""
    if event.session_id in model.session_ids:
        return model

    weight = params.recency_weight
    mastery = dict(model.mastery)
    criterion_bands = dict(model.criterion_bands)
    skill_bands = dict(model.skill_bands)

    def add_result(sub_skill: str, result: float) -> None:
        old = mastery.get(sub_skill, params.initial_mastery)
        mastery[sub_skill] = _blend(old, result, weight)

    for item in event.items:
        add_result(item.sub_skill, 1.0 if item.correct else 0.0)

    for code, band in (event.criteria or {}).items():
        sub_skill = f"{event.skill}.{code}"
        add_result(sub_skill, band / MAX_BAND)
        # The first band is the estimate; later ones are blended in.
        old_band = criterion_bands.get(sub_skill, band)
        criterion_bands[sub_skill] = _blend(old_band, band, weight)

    old_skill_band = skill_bands.get(event.skill, event.band)
    skill_bands[event.skill] = _blend(old_skill_band, event.band, weight)

    return LearnerModel(
        mastery=mastery,
        criterion_bands=criterion_bands,
        skill_bands=skill_bands,
        session_ids=model.session_ids | {event.session_id},
    )


def build_learner_model(
    events: Iterable[AttemptEvent], params: MasteryParams = DEFAULT_PARAMS
) -> LearnerModel:
    """Rebuild one student's model from history, oldest attempt first.

    Sorting means an attempt that was scored late still counts in the right order.
    """
    ordered = sorted(events, key=lambda e: e.completed_at)
    if len({e.user_id for e in ordered}) > 1:
        raise ValueError("events must all belong to one student")
    model = LearnerModel()
    for event in ordered:
        model = apply_event(model, event, params)
    return model
