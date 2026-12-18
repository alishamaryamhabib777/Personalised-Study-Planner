import pytest
from flask import Blueprint, jsonify, request

import app.modules as modules
from app import create_app
from app.extensions import db
from app.models import User
from app.models.content import ContentItem
from app.modules.reading_listening.models import PracticeSession
from app.modules.reading_listening.sessions import send_pending
from app.schemas import AttemptEvent


class Planner:
    """Stands in for POST /api/planner/events."""

    def __init__(self):
        self.status = 202
        self.events = []

    def receive(self):
        if self.status == 500:
            raise RuntimeError("planner crashed")
        if self.status < 300:
            self.events.append(request.get_json())
        return jsonify(status="x"), self.status


@pytest.fixture()
def planner():
    return Planner()


@pytest.fixture()
def app(planner, tmp_path, monkeypatch):
    # The real planner may be merged already, so replace it for these tests.
    monkeypatch.delitem(modules._MODULES, "planner")
    app = create_app("test")
    app.instance_path = str(tmp_path)
    fake = Blueprint("fake_planner", __name__)
    fake.post("/api/planner/events")(planner.receive)
    app.register_blueprint(fake)
    with app.app_context():
        db.create_all()
        db.session.add(
            User(id="u_1", email="u1@example.com", name="Test Student", timezone="Asia/Karachi")
        )
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def content(client):
    settings = {"user_id": "u_1", "planned_task_id": "t_1", "question_count": 10}
    return client.post("/api/reading/generate", json=settings).get_json()


def keys(content):
    item = db.session.get(ContentItem, content["content_id"])
    return {q["id"]: q["answer_key"] for q in item.answer_key["questions"]}


def submit(client, content, answers, **changes):
    body = {
        "user_id": "u_1",
        "content_id": content["content_id"],
        "session_id": content["session_id"],
        "answers": answers,
        "duration_sec": 600,
    }
    return client.post("/api/reading/submit", json=body | changes)


def test_score_and_event(client, content, planner):
    answers = keys(content)
    wrong = next(q["id"] for q in content["questions"] if q["type"] == "tfng")
    answers[wrong] = "NOT GIVEN"
    missing = content["questions"][-1]["id"]
    del answers[missing]
    resp = submit(client, content, answers, time_sec={q: 30.5 for q in answers})
    result = resp.get_json()
    assert resp.status_code == 200
    assert (result["correct"], result["total"], result["scaled_score"]) == (8, 10, 32)
    assert result["band"] == 7.0 and result["band_is_estimate"]
    assert result["by_type"]["tfng"] == {"correct": 1, "total": 2, "avg_time_sec": 30.5}
    assert result["planner"] == {"status": "accepted"}
    row = next(q for q in result["questions"] if q["id"] == wrong)
    assert row["correct_answer"] == "TRUE" and row["evidence_sentence"]

    (sent,) = planner.events  # exactly one
    event = AttemptEvent.model_validate(sent)
    assert event.user_id == "u_1" and event.session_id == content["session_id"]
    assert sent["completed_at"].endswith("+05:00")
    assert event.planned_task_id == "t_1" and event.criteria is None
    assert len(event.items) == 10
    assert event.error_tags == ["misread_not_given", "unanswered"]


def test_time_is_shared_when_not_measured(client, content, planner):
    submit(client, content, {})
    assert {i["time_sec"] for i in planner.events[0]["items"]} == {60.0}


def test_retry_returns_the_saved_result(client, content, planner):
    first = submit(client, content, keys(content)).get_json()
    again = submit(client, content, {}).get_json()
    assert again == first
    assert len(planner.events) == 1


def test_content_counts_only_once(client, content, planner):
    submit(client, content, {})
    resp = submit(client, content, keys(content), session_id="s_other")
    assert resp.status_code == 409
    assert len(planner.events) == 1


def test_session_id_of_another_set_is_refused(client, content, planner):
    submit(client, content, {})
    other = client.post("/api/reading/generate", json={"user_id": "u_1"}).get_json()
    assert submit(client, other, {}, session_id=content["session_id"]).status_code == 409
    assert len(planner.events) == 1


@pytest.mark.parametrize("failure", [404, 500, 503])
def test_event_is_kept_while_the_planner_is_down(client, content, planner, failure):
    planner.status = failure
    result = submit(client, content, {})
    assert result.status_code == 200
    assert result.get_json()["planner"] == {"status": "pending"}
    assert send_pending() == 1
    planner.status = 202
    assert send_pending() == 0
    assert len(planner.events) == 1
    assert send_pending() == 0 and len(planner.events) == 1


def test_rejected_event_is_not_sent_again(client, content, planner):
    planner.status = 400
    assert submit(client, content, {}).get_json()["planner"] == {"status": "rejected"}
    planner.status = 202
    assert send_pending() == 0 and planner.events == []


def test_bad_submissions(client, content):
    assert submit(client, content, {"q99": "x"}).status_code == 400
    assert submit(client, content, {}, duration_sec=-1).status_code == 400
    assert submit(client, content, {}, content_id="c_none").status_code == 404
    assert db.session.query(PracticeSession).count() == 0


def test_only_the_owner_can_open_or_submit(browser, content, auth_headers):
    path = f"/api/reading/content/{content['content_id']}"
    assert browser.get(path, headers=auth_headers).status_code == 404
    body = {
        "content_id": content["content_id"],
        "session_id": "s_1",
        "answers": {},
        "duration_sec": 1,
    }
    resp = browser.post("/api/reading/submit", json=body, headers=auth_headers)
    assert resp.status_code == 404
