from pathlib import Path

import pytest
from pydantic import ValidationError

from app.modules.planner.events import parse_event
from app.modules.planner.taxonomy import SKILLS, SUB_SKILLS

FIXTURES = Path(__file__).parent / "fixtures"

# Part of the error each invalid file must cause, so that a file cannot pass
# the test by failing for an unrelated reason.
EXPECTED_ERRORS = {
    "missing_user_id": "user_id",
    "band_not_half_step": "multiple of 0.5",
    "band_above_nine": "less than or equal to 9",
    "unknown_skill": "skill",
    "unknown_sub_skill": "unknown reading sub_skill",
    "sub_skill_from_other_skill": "unknown reading sub_skill",
    "difficulty_above_one": "items.0.difficulty",
    "correct_not_boolean": "items.0.correct",
    "completed_at_without_timezone": "timezone",
    "reading_without_items": "at least one item",
    "reading_with_criteria": "criteria must be null",
    "writing_without_criteria": "writing criteria must be exactly",
    "writing_with_items": "writing items must be empty",
    "speaking_with_writing_criteria": "speaking criteria must be exactly",
    "unexpected_field": "score",
}


@pytest.mark.parametrize("skill", SKILLS)
def test_valid_event_is_accepted(skill: str) -> None:
    raw = (FIXTURES / "valid" / f"{skill}.json").read_bytes()
    assert parse_event(raw).skill == skill


def test_every_invalid_fixture_has_an_expected_error() -> None:
    files = {path.stem for path in (FIXTURES / "invalid").glob("*.json")}
    assert files == set(EXPECTED_ERRORS)


@pytest.mark.parametrize(("name", "message"), EXPECTED_ERRORS.items())
def test_invalid_event_is_rejected(name: str, message: str) -> None:
    raw = (FIXTURES / "invalid" / f"{name}.json").read_bytes()
    with pytest.raises(ValidationError, match=message):
        parse_event(raw)


def test_broken_json_is_rejected() -> None:
    with pytest.raises(ValidationError):
        parse_event(b"{not json")


@pytest.mark.parametrize("skill", SKILLS)
def test_sub_skill_weights_sum_to_one(skill: str) -> None:
    weights = [s.weight for s in SUB_SKILLS.values() if s.skill == skill]
    assert sum(weights) == pytest.approx(1)


def test_sub_skill_ids_start_with_their_skill() -> None:
    assert all(s.id.startswith(f"{s.skill}.") for s in SUB_SKILLS.values())
