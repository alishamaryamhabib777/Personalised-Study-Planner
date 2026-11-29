def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_module_pings(client):
    for module in ("reading", "listening", "writing", "speaking", "planner"):
        resp = client.get(f"/api/{module}/ping")
        assert resp.status_code == 200, module
        assert resp.get_json()["module"] == module
