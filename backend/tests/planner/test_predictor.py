from datetime import timedelta

import pytest
from helpers import MONDAY, attempt, goal

from app.modules.planner.events import AttemptEvent
from app.modules.planner.params import PARAMS
from app.modules.planner.predictor import (
    chance_text,
    forecast,
    forecast_json,
    improvement_per_week,
)
from app.modules.planner.taxonomy import SKILLS

RULES = PARAMS.prediction


def history(bands: dict[str, list[float]], every_days: int = 7) -> list[AttemptEvent]:
    """Attempts every `every_days` days, the last one on MONDAY."""
    events = []
    for skill, values in bands.items():
        for i, band in enumerate(values):
            day = MONDAY - timedelta(days=every_days * (len(values) - 1 - i))
            events.append(attempt(skill, band, day))
    return events


def flat(band: float, count: int = 4) -> list[AttemptEvent]:
    return history({skill: [band] * count for skill in SKILLS})


def chance(events: list[AttemptEvent], **goal_changes: object) -> float:
    result = forecast(goal(**goal_changes), events, MONDAY)
    assert result.chance is not None
    return result.chance


def test_needs_every_skill() -> None:
    result = forecast(goal(), history({"reading": [6.0], "writing": [6.0]}), MONDAY)
    assert result.chance is None
    assert (
        result.reason
        == "Needs at least one attempt in every skill. Still to do: Listening, Speaking."
    )


def test_exam_date_passed() -> None:
    assert forecast(goal(), flat(6.0), goal().exam_date).chance is None


def test_far_below_target_is_unlikely() -> None:
    assert chance(flat(4.0), target_overall=8.0, exam_date=MONDAY + timedelta(days=14)) < 0.05


def test_far_above_target_is_likely() -> None:
    assert chance(flat(8.5), target_overall=6.0) > 0.95


def test_at_target_is_better_than_even() -> None:
    assert 0.5 < chance(flat(7.0), target_overall=7.0) < 0.95


def test_more_time_helps_a_student_just_below_target() -> None:
    soon = chance(flat(6.5), exam_date=MONDAY + timedelta(days=14))
    later = chance(flat(6.5), exam_date=MONDAY + timedelta(days=84))
    assert later > soon


def test_improving_student_beats_a_flat_one() -> None:
    rising = history({s: [5.5, 6.0, 6.0, 6.5, 6.5] for s in SKILLS})
    steady = history({s: [6.5] * 5 for s in SKILLS})
    assert chance(rising, exam_date=MONDAY + timedelta(days=56)) > chance(
        steady, exam_date=MONDAY + timedelta(days=56)
    )


def test_trend_needs_enough_attempts_and_days() -> None:
    assert improvement_per_week([(0, 5.0), (7, 6.0)], RULES) == (RULES.prior_gain_per_week, 0.0)
    assert (
        improvement_per_week([(0, 5.0), (5, 6.0), (10, 7.0)], RULES)[0] == RULES.prior_gain_per_week
    )


def test_trend_is_pulled_towards_the_default_and_capped() -> None:
    gain, spread = improvement_per_week([(0, 5.0), (7, 5.1), (14, 5.2)], RULES)
    # 0.1 a week from 3 attempts, weighted against the default 0.05 counted 3 times
    assert gain == pytest.approx((3 * 0.1 + 3 * 0.05) / 6)
    assert spread == pytest.approx(0)
    fast, _ = improvement_per_week([(0, 4.0), (7, 6.0), (14, 8.0)], RULES)
    assert fast == RULES.max_gain_per_week
    falling, _ = improvement_per_week([(0, 8.0), (7, 6.0), (14, 4.0)], RULES)
    assert falling == -RULES.max_loss_per_week


def test_projection_stays_on_the_band_scale() -> None:
    rising = history({s: [7.0, 8.0, 9.0] for s in SKILLS})
    result = forecast(goal(exam_date=MONDAY + timedelta(days=300)), rising, MONDAY)
    assert all(f.projected <= 9 for f in result.skills.values())


def test_same_data_same_answer() -> None:
    assert chance(flat(6.5)) == chance(flat(6.5))


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (0.999, "over 95%"),
        (0.95, "over 95%"),
        (0.42, "about 40%"),
        (0.5, "about 50%"),
        (0.03, "under 5%"),
    ],
)
def test_chance_text(value: float, text: str) -> None:
    assert chance_text(value) == text


def test_json_names_the_skill_least_likely_to_reach_its_target() -> None:
    events = history(
        {"reading": [7.0] * 3, "listening": [7.5] * 3, "writing": [5.0] * 3, "speaking": [6.0] * 3}
    )
    body = forecast_json(forecast(goal(), events, MONDAY))
    assert body["available"] is True
    assert body["focus"] == "writing"
    assert body["skills"]["writing"]["current"] == 5.0
    assert body["label"] in {"likely", "possible", "unlikely"}
    assert forecast_json(forecast(goal(), [], MONDAY))["available"] is False
