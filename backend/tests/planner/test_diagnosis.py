import pytest
from helpers import answers, attempt, goal

from app.modules.planner.diagnosis import Cause, diagnose, find_cause
from app.modules.planner.learner_model import build_learner_model
from app.modules.planner.taxonomy import SUB_SKILLS

TFNG = SUB_SKILLS["reading.tfng"]


def test_priority_formula_and_order() -> None:
    criteria = {"tr": 6.0, "cc": 5.0, "lr": 6.5, "gra": 6.0}
    events = [attempt("writing", 6.0, criteria=criteria)]
    model = build_learner_model(events)
    writing = [
        w for w in diagnose(model, goal(), events) if w.sub_skill.skill == "writing"
    ]
    assert writing[0].sub_skill.id == "writing.cc"
    mastery = 0.35 + 0.3 * 5 / 9
    assert writing[0].priority == pytest.approx((7 - 5) * 0.25 * (1 - mastery))


def test_skill_at_target_is_not_a_weakness() -> None:
    events = [attempt("reading", 7.0)]
    found = diagnose(build_learner_model(events), goal(), events)
    assert "reading" not in {w.sub_skill.skill for w in found}


def test_own_skill_target_wins_over_overall_target() -> None:
    events = [attempt("reading", 7.0)]
    strict = goal(skill_targets={"reading": 8.0})
    found = diagnose(build_learner_model(events), strict, events)
    assert "reading" in {w.sub_skill.skill for w in found}


@pytest.mark.parametrize(
    ("items", "cause"),
    [
        (answers("reading.tfng", "1100", time_sec=120.0), Cause.TIME_PRESSURE),
        (
            answers("reading.tfng", "1000") + answers("reading.mcq", "1000"),
            Cause.LANGUAGE_LEVEL,
        ),
        (answers("reading.tfng", "11110", difficulty=0.3), Cause.CARELESS_ERROR),
        # The plan's example: 2 of 6 right here, other question types fine.
        (
            answers("reading.tfng", "110000") + answers("reading.mcq", "1111"),
            Cause.QUESTION_TYPE_GAP,
        ),
        (answers("reading.tfng", "11"), None),
        (answers("reading.mcq", "10"), None),
    ],
)
def test_reading_causes(items: list, cause: Cause | None) -> None:
    assert find_cause(TFNG, [attempt("reading", 6.0, items=items)]) == cause


def test_no_attempts_means_no_cause() -> None:
    assert find_cause(TFNG, []) is None


@pytest.mark.parametrize(
    ("sub_skill", "cause"),
    [
        ("writing.cc", Cause.QUESTION_TYPE_GAP),
        ("writing.gra", Cause.LANGUAGE_LEVEL),
    ],
)
def test_writing_causes(sub_skill: str, cause: Cause) -> None:
    assert find_cause(SUB_SKILLS[sub_skill], [attempt("writing", 6.0)]) == cause
