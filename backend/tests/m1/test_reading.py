import json

import pytest
from fakes import FakeLlm, assert_hides_answers, check_sample, post, use

from app.extensions import db
from app.models.content import ContentItem
from app.modules.reading import generator as reading
from app.modules.reading_listening.schemas import READING_TYPES

PASSAGE = {
    "title": "Bees",
    "paragraphs": [f"Hive number {i} holds honey. " + "bees fly far " * 35 for i in range(7)],
}


def statement(i, key="TRUE", evidence=None):
    return {
        "question": f"Hive {i} has honey.",
        "answer_key": key,
        "evidence_sentence": evidence or f"Hive number {i} holds honey.",
        "difficulty": 0.6,
    }


# The request in docs/integration-contract.md (Tahreem's draft)
PLANNER_REQUEST = {
    "planned_task_id": "t_552",
    "task_type": "practice",
    "sub_skill": "reading.tfng",
    "topic": "science",
    "minutes": 20,
    "difficulty": 0.6,
    "timed": True,
    "question_count": 4,
}


def test_sample_set():
    path = reading.HERE / "samples" / "coral_reefs.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert sum(len(p.split()) for p in data["paragraphs"]) in reading.WORDS
    check_sample("reading", data["questions"], "\n".join(data["paragraphs"]))
    assert {q["type"] for q in data["questions"]} == set(READING_TYPES)


def test_answers_are_never_in_the_reply(client):
    assert_hides_answers(client, "reading")


def test_unknown_student(client):
    assert client.post("/api/reading/generate", json={"user_id": "u_x"}).status_code == 404


def test_planner_request_without_an_llm(client):
    resp = post(client, "reading", **PLANNER_REQUEST)
    body = resp.get_json()
    assert resp.status_code == 201
    assert body["content_id"].startswith("c_") and body["source"] == "sample"
    assert body["planned_task_id"] == "t_552"
    assert [q["sub_skill"] for q in body["questions"]] == ["reading.tfng"] * 4
    assert body["time_limit_sec"] == 4 * 90


def test_starting_test_mixes_types(client):
    body = post(client, "reading", sub_skill=None, question_count=8).get_json()
    assert len({q["type"] for q in body["questions"]}) == 5
    assert [q["id"] for q in body["questions"]] == [f"q{i}" for i in range(1, 9)]


@pytest.mark.parametrize(
    "settings",
    [
        {"sub_skill": "reading.diagram_labelling"},
        {"sub_skill": "listening.note_completion"},
        {"question_types": ["nonsense"]},
        {"question_count": 0},
        {"difficulty": 2},
        {"topic": "x" * 81},
        {"module_type": "general"},
    ],
)
def test_bad_settings(client, settings):
    assert post(client, "reading", **settings).status_code == 400


def test_rejected_questions_are_replaced(client, monkeypatch):
    drafts = [
        statement(0),
        statement(1, evidence="This is not in the text."),  # fails the rule check
        statement(2, key="PERHAPS"),  # not a valid key
        statement(3),  # the validator cannot answer it
        statement(4),
        statement(5),
        statement(6),
    ]
    llm = FakeLlm(PASSAGE, drafts, validator_misses={"Hive 3 has honey."})
    use(monkeypatch, reading, llm)
    body = post(client, "reading", sub_skill="reading.tfng", question_count=4).get_json()
    assert body["source"] == "generated"
    assert [q["question"] for q in body["questions"]] == [
        f"Hive {i} has honey." for i in (0, 4, 5, 6)
    ]
    item = db.session.get(ContentItem, body["content_id"])
    assert item.answer_key["validation"] == {"generated": 7, "rejected": 3}
    # The validator must not be shown the key.
    checks = [p for p in llm.prompts if p.startswith("You check")]
    assert checks and not any("answer_key" in p or "evidence" in p for p in checks)


def test_too_many_rejections_is_an_error(client, monkeypatch):
    drafts = [statement(i, evidence="Not in the text.") for i in range(12)]
    use(monkeypatch, reading, FakeLlm(PASSAGE, drafts))
    resp = post(client, "reading", sub_skill="reading.tfng", question_count=4)
    assert resp.status_code == 502
    assert db.session.query(ContentItem).count() == 0


def test_short_passage_and_broken_llm(client, monkeypatch):
    use(monkeypatch, reading, FakeLlm({"title": "x", "paragraphs": ["too short"]}, []))
    assert post(client, "reading").status_code == 502

    class Broken:
        def invoke(self, prompt):
            raise ConnectionError("secret key sk-123")

    use(monkeypatch, reading, Broken())
    resp = post(client, "reading")
    assert resp.status_code == 502 and "sk-123" not in resp.get_data(True)


@pytest.mark.parametrize("type_name", ["mcq", "matching_headings"])
def test_prompt_shows_the_option_format(type_name):
    """Without it a real LLM invents its own format and every question is rejected."""
    assert '[{"key": ' in reading.RULES[type_name]
