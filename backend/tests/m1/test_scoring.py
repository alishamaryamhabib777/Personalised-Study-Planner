import pytest

from app.modules.reading_listening.bands import _TABLES, band_for, scaled_score
from app.modules.reading_listening.schemas import TYPES, Question
from app.modules.reading_listening.scoring import mark, normalise, within_limit


def question(key: str, type_name: str = "short_answer", **changes) -> Question:
    skill = "reading" if type_name in TYPES["reading"] else "listening"
    values = {
        "id": "q1",
        "type": type_name,
        "sub_skill": f"{skill}.{type_name}",
        "question": "?",
        "answer_key": key,
        "evidence_sentence": "x",
        "difficulty": 0.5,
        "max_words": 2 if TYPES[skill][type_name].kind == "text" else None,
    }
    return Question(**(values | changes))


@pytest.mark.parametrize(
    ("raw", "band"), [(40, 9.0), (39, 9.0), (30, 7.0), (27, 6.5), (26, 6.0), (0, 0.0)]
)
def test_academic_reading_bands(raw, band):
    assert band_for("reading", "academic", raw) == band


def test_general_training_is_stricter():
    assert band_for("reading", "general_training", 30) == 6.0


def test_every_table_covers_0_to_40_in_half_bands():
    for skill in ("reading", "listening"):
        for module_type in _TABLES[skill]:
            bands = [band_for(skill, module_type, raw) for raw in range(41)]
            assert bands == sorted(bands)
            assert bands[0] == 0 and bands[40] == 9
            assert all(b * 2 == int(b * 2) for b in bands)


def test_short_sets_are_scaled_to_40():
    assert scaled_score(8, 8) == 40
    assert scaled_score(5, 8) == 25
    assert scaled_score(27, 40) == 27
    assert scaled_score(1, 16) == 3  # 2.5 rounds up
    for correct, total in ((0, 0), (5, 4), (-1, 4)):
        with pytest.raises(ValueError):
            scaled_score(correct, total)


@pytest.mark.parametrize(
    ("answer", "key"),
    [
        ("  Grazing   FISH. ", "grazing fish"),
        ("the cinema", "cinema"),
        ("colour", "color"),
        ("Centre", "center"),
        ("three", "3"),
        ("£1,500", "1500"),
        ("6:45", "6.45"),
        ("well-known", "well known"),
        ("50 per cent", "50%"),
        ("0771555019", "0771 555 019"),
    ],
)
def test_equal_answers(answer, key):
    assert normalise(answer) == normalise(key)
    assert mark(question(key), answer).correct


@pytest.mark.parametrize(
    ("answer", "fits"),
    [
        ("night shift", True),
        ("night shift 24", True),
        ("the long night", False),
        ("well-known writer", True),
        ("0771 555 019", True),
        ("14 May 2027", False),
        ("6.45 pm", True),
    ],
)
def test_word_limit(answer, fits):
    assert within_limit(answer, 2) is fits


def test_word_limit_beats_a_right_answer():
    answer = "lots of grazing fish"
    marked = mark(question("fish", accepted_variants=[answer]), answer)
    assert not marked.correct
    assert marked.error_tag == "word_limit_exceeded"


def test_variants_and_error_tags():
    q = question("underwater nurseries", accepted_variants=["nurseries"])
    assert mark(q, "nurseries").correct
    assert mark(q, "underwater nurserys").error_tag == "spelling"
    assert mark(q, "boats").error_tag is None
    assert mark(q, "  ").error_tag == "unanswered"
    assert mark(q, None).error_tag == "unanswered"
    assert mark(question("1998"), "1999").error_tag is None
    assert not mark(q, "...").correct


def test_true_false_not_given():
    q = question("NOT GIVEN", "tfng")
    assert mark(q, "not  given").correct and mark(q, "NG").correct
    assert mark(q, "FALSE").error_tag == "misread_not_given"
    assert mark(question("TRUE", "tfng"), "NOT GIVEN").error_tag == "misread_not_given"
    assert mark(question("TRUE", "tfng"), "FALSE").error_tag is None
    assert not mark(question("TRUE", "tfng"), "maybe").correct


def test_choice():
    assert mark(question("B", "mcq"), "b").correct
    assert not mark(question("B", "mcq"), "A").correct
