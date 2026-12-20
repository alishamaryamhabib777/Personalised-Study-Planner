"""SRS 5.1 acceptance tests for the planner, run on the real app (create_app)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app.extensions import db
from app.models import SubSkill
from app.modules.planner.routes import init_planner
from app.modules.planner.taxonomy import SUB_SKILLS

MONDAY_9AM = datetime(2027, 2, 8, 9, 0, tzinfo=UTC)  # user u_1 is on UTC


class Clock:
    def __init__(self) -> None:
        self.now = MONDAY_9AM

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock(app: Flask) -> Clock:
    clock = Clock()

    class NoContent:
        def generate(self, skill: str, request: dict[str, Any]) -> str:
            return f"c_{skill}"

    init_planner(app, generator=NoContent(), clock=clock)
    db.session.add_all(
        SubSkill(id=s.id, skill=s.skill, name=s.name, weight=s.weight) for s in SUB_SKILLS.values()
    )
    db.session.commit()
    return clock


@pytest.fixture
def student(browser: FlaskClient, clock: Clock) -> dict[str, str]:
    """A logged-in student with a plan."""
    headers = {"Authorization": f"Bearer {create_access_token('u_1')}"}
    goal = {
        "module_type": "academic",
        "target_overall": 7.0,
        "exam_date": "2027-03-15",
        "minutes_per_day": 60,
    }
    assert browser.post("/api/onboarding", json=goal, headers=headers).status_code == 201
    return headers


def event(skill: str, band: float, **changes: Any) -> dict[str, Any]:
    codes = {"writing": ("tr", "cc", "lr", "gra"), "speaking": ("fc", "lr", "gra", "pr")}
    items = [
        {
            "sub_skill": f"{skill}.note_completion" if skill == "listening" else "reading.tfng",
            "correct": True,
            "time_sec": 40,
            "difficulty": 0.5,
        }
    ]
    return {
        "user_id": "u_1",
        "session_id": f"s_{skill}_{band}_{changes.get('planned_task_id')}",
        "skill": skill,
        "module_type": "academic",
        "completed_at": "2027-02-08T10:00:00+00:00",
        "duration_sec": 600,
        "band": band,
        "criteria": dict.fromkeys(codes[skill], band) if skill in codes else None,
        "items": [] if skill in codes else items,
        "error_tags": [],
        "planned_task_id": None,
    } | changes


def plan(browser: FlaskClient, headers: dict[str, str]) -> list[dict[str, Any]]:
    days = browser.get("/api/planner/plan?days=10", headers=headers).json["days"]
    return [task for day in days for task in day["tasks"]]


def test_at_02_overall_band(browser: FlaskClient, student: dict[str, str]) -> None:
    """Skill bands 6.5, 6.5, 5.5, 7.0 (mean 6.375) give an overall band of 6.5."""
    for skill, band in [("reading", 6.5), ("listening", 6.5), ("writing", 5.5), ("speaking", 7.0)]:
        response = browser.post("/api/planner/events", json=event(skill, band), headers=student)
        assert response.status_code == 202
    assert browser.get("/api/progress", headers=student).json["overall"] == 6.5


def test_at_05_only_tuesday_onwards_changes(
    browser: FlaskClient, student: dict[str, str], clock: Clock
) -> None:
    """Complete Monday's tasks, then trigger re-planning: only Tuesday onwards changes."""
    before = plan(browser, student)
    monday = [t for t in before if t["date"] == "2027-02-08"]
    assert monday
    for task in monday:
        body = event(task["skill"], 8.5, planned_task_id=task["id"])
        assert browser.post("/api/planner/events", json=body, headers=student).status_code == 202

    clock.now = MONDAY_9AM + timedelta(hours=10)  # still Monday
    after = plan(browser, student)
    monday_after = [t for t in after if t["date"] == "2027-02-08"]
    assert [t["id"] for t in monday_after] == [t["id"] for t in monday]
    assert {t["status"] for t in monday_after} == {"done"}
    unchanged = ("id", "date", "title", "minutes", "reason")
    assert [{k: t[k] for k in unchanged} for t in monday_after] == [
        {k: t[k] for k in unchanged} for t in monday
    ]
    later_before = [(t["date"], t["title"]) for t in before if t["date"] > "2027-02-08"]
    later_after = [(t["date"], t["title"]) for t in after if t["date"] > "2027-02-08"]
    assert later_after != later_before


def test_at_06_event_without_user_id_is_rejected(
    browser: FlaskClient, student: dict[str, str]
) -> None:
    """Send an event without user_id: rejected, plan unchanged."""
    before = plan(browser, student)
    body = event("reading", 6.0)
    del body["user_id"]
    response = browser.post("/api/planner/events", json=body, headers=student)
    assert response.status_code == 400
    assert plan(browser, student) == before
    assert browser.get("/api/progress", headers=student).json["trajectory"]["reading"] == []
