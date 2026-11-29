def _register(client, email="ali@example.com"):
    return client.post(
        "/api/auth/register",
        json={"email": email, "name": "Ali", "password": "password123"},
    )


def test_register_returns_tokens(client):
    resp = _register(client)
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["access_token"] and body["refresh_token"]
    assert body["user"]["email"] == "ali@example.com"


def test_register_rejects_duplicate(client):
    _register(client)
    assert _register(client).status_code == 409


def test_register_validates_input(client):
    assert client.post("/api/auth/register", json={}).status_code == 400
    assert (
        client.post(
            "/api/auth/register",
            json={"email": "a@b.com", "name": "A", "password": "short"},
        ).status_code
        == 400
    )


def test_login_and_me(client, auth_headers):
    resp = client.get("/api/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.get_json()["user"]["email"] == "ali@example.com"


def test_login_wrong_password(client):
    _register(client)
    resp = client.post(
        "/api/auth/login", json={"email": "ali@example.com", "password": "wrongpass1"}
    )
    assert resp.status_code == 401


def test_protected_endpoint_requires_token(client):
    assert client.post("/api/reading/generate", json={}).status_code == 401
