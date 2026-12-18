import pytest

from app.identity import current_user_id

PATH = "/whoami"


@pytest.fixture(autouse=True)
def whoami(app):
    app.post(PATH)(lambda: {"user_id": current_user_id()})


def test_browser_needs_a_token(browser):
    assert browser.post(PATH, json={"user_id": "u_1"}).status_code == 401


def test_browser_cannot_claim_to_be_internal(browser):
    headers = {"ielts.internal": "1", "Ielts-Internal": "1"}
    assert browser.post(PATH, json={"user_id": "u_1"}, headers=headers).status_code == 401


def test_logged_in_student(browser, auth_headers):
    me = browser.get("/api/auth/me", headers=auth_headers).get_json()["user"]["id"]
    assert browser.post(PATH, json={}, headers=auth_headers).get_json() == {"user_id": me}


def test_student_cannot_act_for_another(browser, auth_headers):
    resp = browser.post(PATH, json={"user_id": "u_1"}, headers=auth_headers)
    assert resp.status_code == 403


def test_internal_call_names_the_student(client):
    assert client.post(PATH, json={"user_id": "u_1"}).get_json() == {"user_id": "u_1"}
    assert client.post(PATH, json={}).status_code == 400
