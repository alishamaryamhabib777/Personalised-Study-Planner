import json
from pathlib import Path

import pytest

from app.modules.planner.events import AttemptEvent, parse_event
from app.modules.planner.learner_model import (
    LearnerModel,
    apply_event,
    build_learner_model,
    overall_band,
    round_band,
)
from app.modules.planner.params import MasteryParams

FIXTURES = Path(__file__).parent / "fixtures"
PARAMS = MasteryParams(recency_weight=0.3, initial_mastery=0.5)


def load(skill: str) -> AttemptEvent:
    return parse_event((FIXTURES / "valid" / f"{skill}.json").read_bytes())


def load_history() -> list[AttemptEvent]:
    rows = json.loads((FIXTURES / "history.json").read_text(encoding="utf-8"))
    return [parse_event(json.dumps(row)) for row in rows]


@pytest.mark.parametrize(
    ("value", "expected"), [(6.25, 6.5), (6.75, 7.0), (6.125, 6.0), (0, 0), (9, 9)]
)
def test_round_band(value: float, expected: float) -> None:
    assert round_band(value) == expected


def test_overall_band_at_02() -> None:
    assert overall_band([6.5, 6.5, 5.5, 7.0]) == 6.5


def test_question_results_update_mastery() -> None:
    model = apply_event(LearnerModel(), load("reading"), PARAMS)
    assert model.mastery["reading.tfng"] == pytest.approx(0.35)  # 0.7*0.5 + 0.3*0
    assert model.mastery["reading.matching_headings"] == pytest.approx(0.65)


def test_items_are_applied_in_order() -> None:
    model = apply_event(LearnerModel(), load("listening"), PARAMS)
    # right then wrong: 0.5 -> 0.65 -> 0.455
    assert model.mastery["listening.note_completion"] == pytest.approx(0.455)


def test_criterion_bands_update_mastery() -> None:
    model = apply_event(LearnerModel(), load("writing"), PARAMS)
    assert model.mastery["writing.cc"] == pytest.approx(0.35 + 0.3 * 5.5 / 9)
    assert model.criterion_bands["writing.cc"] == 5.5


def test_repeated_session_changes_nothing() -> None:
    once = apply_event(LearnerModel(), load("reading"), PARAMS)
    assert apply_event(once, load("reading"), PARAMS) == once


def test_later_bands_are_blended() -> None:
    model = build_learner_model(load_history(), PARAMS)
    assert model.skill_bands["reading"] == pytest.approx(0.7 * 6.0 + 0.3 * 6.5)
    assert model.criterion_bands["writing.cc"] == pytest.approx(0.7 * 5.0 + 0.3 * 5.5)


def test_history_order_does_not_matter() -> None:
    history = load_history()
    assert build_learner_model(history[::-1], PARAMS) == build_learner_model(
        history, PARAMS
    )


def test_overall_band_needs_all_four_skills() -> None:
    history = load_history()
    assert build_learner_model(history[:3], PARAMS).overall_band() is None
    # rounded skill bands 6.0, 7.5, 5.5, 6.5 -> mean 6.375
    assert build_learner_model(history, PARAMS).overall_band() == 6.5


def test_events_from_two_students_are_refused() -> None:
    other = load("writing").model_copy(update={"user_id": "u_2"})
    with pytest.raises(ValueError, match="one student"):
        build_learner_model([load("reading"), other], PARAMS)
