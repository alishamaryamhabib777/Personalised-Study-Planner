import json
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import JWTManager, create_access_token
from flask_sqlalchemy import SQLAlchemy
from helpers import MONDAY
from sqlalchemy import event, select

from app.identity import InternalClient
from app.models import Base, Mastery, PlanTask, StudyPlan, SubSkill, User
from app.modules.planner.routes import init_planner, planner_bp, run_nightly
from app.modules.planner.taxonomy import SUB_SKILLS

FIXTURES = Path(__file__).parent / "fixtures"
# 09:00 in Karachi on Monday 8 February 2027
NOW = datetime(2027, 2, 8, 4, 0, tzinfo=UTC)


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def app(clock: Clock) -> Iterator[Flask]:
    app = Flask(__name__)
    app.test_client_class = InternalClient
    app.config["JWT_SECRET_KEY"] = "test-secret-key-that-is-long-enough"
    JWTManager(app)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
    db = SQLAlchemy(metadata=Base.metadata)
    db.init_app(app)
    app.register_blueprint(planner_bp)
    init_planner(app, clock=clock)

    # Stands in for a skill module's /generate endpoint.
    @app.post("/api/<skill>/generate")
    def generate(skill: str) -> dict[str, Any]:
        return {"content_id": f"c_{skill}"}

    with app.app_context():
        event.listen(db.engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
        db.create_all()
        db.session.add(
            User(
                id="u_1042",
                email="ali@example.com",
                name="Ali",
                timezone="Asia/Karachi",
            )
        )
        db.session.add_all(
            SubSkill(id=s.id, skill=s.skill, name=s.name, weight=s.weight)
            for s in SUB_SKILLS.values()
        )
        db.session.commit()
        yield app


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


def onboard(client: FlaskClient, **changes: Any) -> Any:
    body = {
        "user_id": "u_1042",
        "module_type": "academic",
        "target_overall": 7.0,
        "exam_date": "2027-03-15",
        "minutes_per_day": 90,
        "days_off": [6],
    }
    return client.post("/api/onboarding", json=body | changes)


def fixture_event(name: str, **changes: Any) -> dict[str, Any]:
    data = json.loads((FIXTURES / "valid" / f"{name}.json").read_text("utf-8"))
    return data | changes


def todays(client: FlaskClient) -> list[dict[str, Any]]:
    response = client.get("/api/planner/today?user_id=u_1042")
    assert response.status_code == 200
    return response.json["tasks"]


# --- onboarding ---


def test_general_training_is_passed_to_the_generators(client: FlaskClient, app: Flask) -> None:
    sent = []

    class Recorder:
        def generate(self, skill: str, request: dict[str, Any]) -> str:
            sent.append(request)
            return "c_1"

    app.extensions["planner"]["generator"] = Recorder()
    onboard(client, module_type="general_training")
    assert sent and {r["module_type"] for r in sent} == {"general_training"}


def test_onboarding_creates_plan_starting_with_the_test(client: FlaskClient) -> None:
    response = onboard(client)
    assert response.status_code == 201
    tasks = response.json["today"]
    tests = [t for t in tasks if t["task_type"] == "diagnostic"]
    assert len(tests) == 4
    assert sum(t["minutes"] for t in tests) == 40
    assert all(t["reason"] for t in tasks)
    assert all(t["content_id"] == f"c_{t['skill']}" for t in tasks)
    assert todays(client) == tasks


def test_onboarding_again_changes_the_goal(client: FlaskClient, app: Flask) -> None:
    onboard(client)
    response = onboard(client, minutes_per_day=30)
    assert response.status_code == 200
    with app.app_context():
        db = app.extensions["sqlalchemy"].session
        tuesday = db.scalars(
            select(PlanTask).where(PlanTask.date == MONDAY + timedelta(days=1))
        ).all()
        assert sum(t.minutes for t in tuesday) <= 30
        assert len(db.scalars(select(StudyPlan)).all()) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"exam_date": "2027-02-14"},  # six days away
        {"minutes_per_day": 10},
        {"target_overall": 3.5},
        {"target_overall": 6.3},
        {"days_off": [0, 1, 2, 3, 4, 5, 6]},
        {"module_type": "general"},
        {"skill_targets": {"maths": 7.0}},
    ],
)
def test_bad_onboarding_is_refused(client: FlaskClient, changes: dict) -> None:
    assert onboard(client, **changes).status_code == 400


def test_unknown_user_cannot_onboard(client: FlaskClient) -> None:
    assert onboard(client, user_id="nobody").status_code == 404


def test_goal_can_be_read_back(client: FlaskClient) -> None:
    assert client.get("/api/onboarding?user_id=u_1042").status_code == 404
    onboard(client, skill_targets={"writing": 7.5})
    goal = client.get("/api/onboarding?user_id=u_1042").json
    assert goal == {
        "module_type": "academic",
        "target_overall": 7.0,
        "skill_targets": {"writing": 7.5},
        "exam_date": "2027-03-15",
        "minutes_per_day": 90,
        "days_off": [6],
    }


# --- plan for the calendar ---


def test_plan_lists_every_day_including_days_off(client: FlaskClient) -> None:
    onboard(client)
    body = client.get("/api/planner/plan?user_id=u_1042&days=7").json
    assert body["today"] == "2027-02-08"
    days = body["days"]
    assert [d["date"] for d in days] == [f"2027-02-{n:02d}" for n in range(8, 15)]
    sunday = days[6]
    assert sunday["day_off"] and sunday["tasks"] == []
    assert all(d["tasks"] for d in days[:6])
    assert days[0]["tasks"] == todays(client)


def test_plan_stops_before_the_exam(client: FlaskClient) -> None:
    onboard(client)
    body = client.get("/api/planner/plan?user_id=u_1042&from=2027-03-10&days=30").json
    assert body["days"][-1]["date"] == "2027-03-14"


@pytest.mark.parametrize("query", ["from=tomorrow", "days=0", "days=100", "days=x"])
def test_bad_plan_request(client: FlaskClient, query: str) -> None:
    onboard(client)
    assert client.get(f"/api/planner/plan?user_id=u_1042&{query}").status_code == 400


def test_plan_before_onboarding(client: FlaskClient) -> None:
    assert client.get("/api/planner/plan?user_id=u_1042").status_code == 404


# --- events ---


def test_event_updates_the_mastery_table(client: FlaskClient, app: Flask) -> None:
    onboard(client)
    client.post("/api/planner/events", json=fixture_event("reading"))
    client.post("/api/planner/events", json=fixture_event("writing"))
    with app.app_context():
        db = app.extensions["sqlalchemy"].session
        rows = {m.sub_skill_id: m for m in db.scalars(select(Mastery))}
    assert rows["reading.tfng"].mastery == pytest.approx(0.35)
    assert rows["reading.tfng"].band_estimate is None
    assert rows["writing.cc"].band_estimate == 5.5


def test_event_is_saved_and_plan_updated(client: FlaskClient, app: Flask) -> None:
    onboard(client)
    task = next(t for t in todays(client) if t["skill"] == "reading")
    body = fixture_event("reading", planned_task_id=task["id"])
    response = client.post("/api/planner/events", json=body)
    assert (response.status_code, response.json) == (202, {"status": "accepted"})
    assert next(t for t in todays(client) if t["id"] == task["id"])["status"] == "done"


def test_repeated_event_is_accepted_once(client: FlaskClient) -> None:
    onboard(client)
    body = fixture_event("writing", planned_task_id=None)
    assert client.post("/api/planner/events", json=body).json["status"] == "accepted"
    again = client.post("/api/planner/events", json=body)
    assert (again.status_code, again.json) == (202, {"status": "duplicate"})


def test_at_06_event_without_user_id_is_rejected(client: FlaskClient) -> None:
    onboard(client)
    before = todays(client)
    body = fixture_event("reading")
    del body["user_id"]
    response = client.post("/api/planner/events", json=body)
    assert response.status_code == 400
    assert response.json["details"][0]["loc"] == ["user_id"]
    assert todays(client) == before


def test_event_for_unknown_user_is_rejected(client: FlaskClient) -> None:
    body = fixture_event("reading", user_id="nobody")
    assert client.post("/api/planner/events", json=body).status_code == 400


def test_unknown_task_id_is_saved_as_self_started(client: FlaskClient) -> None:
    onboard(client)
    body = fixture_event("speaking", planned_task_id="t_not_mine")
    assert client.post("/api/planner/events", json=body).status_code == 202


def test_event_before_onboarding_is_kept(client: FlaskClient) -> None:
    body = fixture_event("listening")
    assert client.post("/api/planner/events", json=body).json["status"] == "accepted"
    onboard(client)
    tests = [t for t in todays(client) if t["task_type"] == "diagnostic"]
    assert "listening" not in {t["skill"] for t in tests}


# --- progress ---


def test_progress_shows_trajectory_and_criteria(client: FlaskClient) -> None:
    onboard(client)
    for name in ("reading", "listening", "writing", "speaking"):
        client.post("/api/planner/events", json=fixture_event(name, planned_task_id=None))
    body = client.get("/api/progress?user_id=u_1042").json
    assert body["trajectory"]["reading"] == [{"date": "2027-02-10", "band": 6.5, "estimate": 6.5}]
    assert body["criteria"]["writing"] == {"tr": 6.0, "cc": 5.5, "lr": 6.5, "gra": 6.0}
    assert body["overall"] == 6.5  # 6.5, 7.5, 6.0, 6.5
    assert body["targets"]["reading"] == 7.0
    assert "practice estimates" in body["note"]


def test_progress_for_unknown_user(client: FlaskClient) -> None:
    assert client.get("/api/progress?user_id=nobody").status_code == 404


# --- overnight run ---


def test_nightly_moves_missed_tasks(client: FlaskClient, app: Flask, clock: Clock) -> None:
    onboard(client)
    clock.now = NOW + timedelta(days=1)
    with app.app_context():
        db = app.extensions["sqlalchemy"].session
        user = db.get(User, "u_1042")
        failed = run_nightly(db, user, date(2027, 2, 9))
        assert failed == []
        monday = db.scalars(select(PlanTask).where(PlanTask.date == MONDAY)).all()
        assert {t.status for t in monday} == {"missed"}
        moved = db.scalars(select(PlanTask).where(PlanTask.moved_from == MONDAY)).all()
        assert {t.task_type for t in moved} >= {"diagnostic"}
    assert all(t["content_id"] for t in todays(client))


def test_nightly_command_runs_only_at_night(app: Flask, client: FlaskClient, clock: Clock) -> None:
    onboard(client)
    runner = app.test_cli_runner()
    assert runner.invoke(args=["planner", "nightly"]).output == ""  # 09:00 local
    clock.now = datetime(2027, 2, 8, 22, 0, tzinfo=UTC)  # 03:00 Tuesday local
    result = runner.invoke(args=["planner", "nightly"])
    assert result.output == "u_1042: ready, 0 without content\n"
    assert runner.invoke(args=["planner", "nightly"]).output == ""  # once a night


def test_one_failing_student_does_not_stop_the_nightly_run(
    app: Flask, client: FlaskClient, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    with app.app_context():
        db = app.extensions["sqlalchemy"].session
        db.add(User(id="u_2001", email="sara@example.com", name="Sara", timezone="Asia/Karachi"))
        db.commit()
    onboard(client)
    onboard(client, user_id="u_2001")

    from app.modules.planner import routes

    real_run = routes.run_nightly

    def flaky_run(db: Any, user: User, today: date) -> list[str]:
        if user.id == "u_1042":
            raise RuntimeError("generator crashed")
        return real_run(db, user, today)

    monkeypatch.setattr(routes, "run_nightly", flaky_run)
    clock.now = datetime(2027, 2, 8, 22, 0, tzinfo=UTC)  # 03:00 Tuesday local
    result = app.test_cli_runner().invoke(args=["planner", "nightly"])

    assert result.exit_code == 1
    assert "u_1042: failed, will retry next hour" in result.output
    assert "u_2001: ready, 0 without content" in result.output
    with app.app_context():
        db = app.extensions["sqlalchemy"].session
        plans = {p.user_id: p.last_nightly_on for p in db.scalars(select(StudyPlan))}
    assert plans["u_1042"] is None  # retried next hour
    assert plans["u_2001"] == date(2027, 2, 9)


# --- login ---


def test_a_browser_only_reaches_its_own_data(client: FlaskClient, app: Flask) -> None:
    onboard(client)
    browser = FlaskClient(app, app.response_class)
    own = {"Authorization": f"Bearer {create_access_token('u_1042')}"}
    other = {"Authorization": f"Bearer {create_access_token('u_other')}"}
    for path in ("/api/planner/today", "/api/progress"):
        assert browser.get(f"{path}?user_id=u_1042").status_code == 401
        assert browser.get(f"{path}?user_id=u_1042", headers=other).status_code == 403
        assert browser.get(path, headers=own).status_code == 200
    event = fixture_event("reading", planned_task_id=None)
    assert browser.post("/api/planner/events", json=event).status_code == 401
    assert browser.post("/api/planner/events", json=event, headers=other).status_code == 403
    assert browser.post("/api/onboarding", json={"user_id": "u_1042"}).status_code in (400, 401)


def test_browser_onboards_and_reads_its_plan_with_only_a_login(app: Flask) -> None:
    browser = FlaskClient(app, app.response_class)
    own = {"Authorization": f"Bearer {create_access_token('u_1042')}"}
    goal = {
        "module_type": "academic",
        "target_overall": 7.0,
        "exam_date": "2027-03-15",
        "minutes_per_day": 90,
    }
    assert browser.get("/api/onboarding", headers=own).status_code == 404
    assert browser.post("/api/onboarding", json=goal, headers=own).status_code == 201
    assert browser.get("/api/onboarding", headers=own).json["target_overall"] == 7.0
    plan = browser.get("/api/planner/plan", headers=own)
    assert plan.status_code == 200
    assert plan.json["days"][0]["tasks"]
