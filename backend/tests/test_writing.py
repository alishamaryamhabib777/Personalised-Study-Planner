from app.modules.writing.scorer import round_half, score_essay, word_count


def test_word_count_and_half_bands():
    assert word_count("I am a student.") == 4
    assert round_half(6.24) == 6.0
    assert round_half(6.25) == 6.5


def test_short_task2_is_flagged():
    result = score_essay("This is a short answer.", 2)
    assert result["under_word_limit"] is True
    assert "under_word_limit" in result["error_tags"]
    assert set(result["criteria"]) == {"tr", "cc", "lr", "gra"}


def test_generate_and_open_task2(client):
    made = client.post(
        "/api/writing/generate",
        json={"user_id": "u_1", "task": 2, "essay_type": "discussion", "planned_task_id": "t_w1"},
    )
    assert made.status_code == 200
    data = made.json
    assert data["content_id"].startswith("c_")
    assert data["task"] == 2
    assert data["planned_task_id"] == "t_w1"
    opened = client.get(f"/api/writing/content/{data['content_id']}?user_id=u_1")
    assert opened.status_code == 200
    assert opened.json["prompt"] == data["prompt"]


def test_generate_academic_task1_with_chart(client):
    made = client.post(
        "/api/writing/generate",
        json={"user_id": "u_1", "task": 1, "chart": "bar", "topic": "cycling"},
    )
    assert made.status_code == 200
    assert made.json["task"] == 1
    assert made.json["chart"]["type"] == "bar"
    assert len(made.json["chart"]["labels"]) == 5


def test_submit_emits_exactly_one_writing_event(client, monkeypatch):
    sent = []

    def fake_emit(event):
        sent.append(event)
        return {"status_code": 202, "status": "accepted"}

    monkeypatch.setattr("app.modules.writing.routes.emit_attempt_event", fake_emit)
    response = client.post(
        "/api/writing/submit",
        json={
            "user_id": "u_1",
            "session_id": "s_w1",
            "essay": (
                "Firstly, technology saves time. Moreover, it improves communication. "
                "However, students need to understand its risks. "
                "In conclusion, balanced use is important."
            ),
            "duration_sec": 900,
            "planned_task_id": "t_w1",
        },
    )
    assert response.status_code == 200
    assert set(response.json["criteria"]) == {"tr", "cc", "lr", "gra"}
    assert len(sent) == 1
    assert sent[0].skill == "writing"
    assert sent[0].items == []


def test_submit_requires_essay(client):
    response = client.post(
        "/api/writing/submit",
        json={"user_id": "u_1", "session_id": "s_w2"},
    )
    assert response.status_code == 422


def test_browser_requires_login(browser):
    assert browser.post("/api/writing/generate", json={"task": 2}).status_code == 401


def test_pie_chart_shares_add_up_to_100():
    from app.modules.writing.generator import build_task1

    for seed in range(50):
        made = build_task1("pie", "academic", None, seed)
        values = made["chart"]["series"][0]["values"]
        assert sum(values) == 100
        assert min(values) > 0
        assert "pie chart" in made["prompt"]


def test_task1_charts_vary_between_requests():
    from app.modules.writing.generator import build_task1

    charts = {
        (made["chart"]["title"], tuple(made["chart"]["series"][0]["values"]))
        for made in (build_task1("line", "academic", None, seed) for seed in range(10))
    }
    assert len(charts) > 5
    # The same seed still gives the same chart, so content can be rebuilt.
    assert (
        build_task1("bar", "academic", None, 7)["chart"]
        == build_task1("bar", "academic", None, 7)["chart"]
    )
