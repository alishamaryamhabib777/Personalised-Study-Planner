def _register(client, email="ali@example.com", **extra):
    return client.post(
        "/api/auth/register",
        json={"email": email, "name": "Ali", "password": "password123"} | extra,
    )


def test_register_returns_tokens(browser):
    resp = _register(browser, timezone="Asia/Karachi")
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["access_token"] and body["refresh_token"]
    assert body["user"]["email"] == "ali@example.com"
    assert body["user"]["id"].startswith("u_")
    assert body["user"]["timezone"] == "Asia/Karachi"


def test_register_rejects_duplicate(browser):
    _register(browser)
    assert _register(browser).status_code == 409


def test_register_validates_input(browser):
    assert browser.post("/api/auth/register", json={}).status_code == 400
    assert _register(browser, password="short").status_code == 400
    assert _register(browser, timezone="Mars/Base").status_code == 400
    assert _register(browser, name=5).status_code == 400


def test_login_and_me(browser, auth_headers):
    login = browser.post(
        "/api/auth/login", json={"email": "Ali@example.com", "password": "password123"}
    )
    assert login.status_code == 200
    resp = browser.get("/api/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.get_json()["user"]["email"] == "ali@example.com"


def test_login_wrong_password(browser):
    _register(browser)
    for email in ("ali@example.com", "nobody@example.com", "u1@example.com"):
        resp = browser.post("/api/auth/login", json={"email": email, "password": "wrongpass1"})
        assert resp.status_code == 401


def test_refresh(browser):
    token = _register(browser).get_json()["refresh_token"]
    resp = browser.post("/api/auth/refresh", headers={"Authorization": f"Bearer {token}"})
    assert resp.get_json()["access_token"]
