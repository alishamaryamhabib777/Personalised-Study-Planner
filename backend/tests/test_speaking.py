from app.modules.speaking.analysis import Token, analyze, tokens_from_transcript
from app.modules.speaking.band import predict, round_half
from app.modules.speaking.bank import build_session


def make_tokens(words: list[str], gaps: dict[int, float] | None = None) -> list[Token]:
    """Words of 0.3s each; 0.1s gap before each word unless overridden in `gaps`."""
    gaps = gaps or {}
    t, out = 0.0, []
    for i, w in enumerate(words):
        t += gaps.get(i, 0.1)
        out.append(Token(w, start=t, end=t + 0.3, confidence=0.9))
        t += 0.3
    return out


def test_fillers_counted():
    f, _ = analyze(make_tokens(["so", "um", "i", "went", "home", "you", "know"]))
    assert f.fillers == 2


def test_like_not_filler_when_verb():
    f, _ = analyze(make_tokens(["i", "like", "football"]))
    assert f.fillers == 0


def test_long_pause_counted_and_marked():
    f, marks = analyze(make_tokens(["i", "went", "to", "the", "shop"], gaps={3: 1.5}))
    assert f.pauses_over_1s == 1
    assert marks[3]["pause_before"] is True


def test_self_correction_repeat_and_marker():
    f, _ = analyze(make_tokens(["i", "went", "went", "to", "the", "i", "mean", "the", "shop"]))
    assert f.self_corrections == 2


def test_no_timestamps_still_works():
    f, _ = analyze(tokens_from_transcript("I went to the market because it was cheap"), 10)
    assert f.pauses_over_1s == 0
    assert f.wpm is not None


def test_round_half():
    assert round_half(6.25) == 6.5
    assert round_half(6.75) == 7.0
    assert round_half(6.1) == 6.0


def test_bands_valid_half_steps():
    f, _ = analyze(make_tokens(["well", "i", "think", "that", "because", "it", "is", "useful"]))
    result = predict(f)
    for band in [result["overall"], *result["criteria"].values()]:
        assert 0 <= band <= 9 and (band * 2) % 1 == 0


def test_more_fillers_lower_fluency():
    clean = [
        "i",
        "enjoy",
        "reading",
        "because",
        "it",
        "helps",
        "me",
        "relax",
        "after",
        "a",
        "long",
        "day",
        "at",
        "work",
    ]
    messy = [
        "um",
        "i",
        "enjoy",
        "um",
        "reading",
        "um",
        "because",
        "it",
        "uh",
        "helps",
        "me",
        "um",
        "relax",
        "after",
        "uh",
        "a",
        "long",
        "day",
    ]
    good, _ = analyze(make_tokens(clean))
    bad, _ = analyze(make_tokens(messy))
    assert predict(bad)["criteria"]["fc"] < predict(good)["criteria"]["fc"]


def test_session_has_three_parts():
    s = build_session({"seed": 1})
    assert s["part1"]["questions"] and s["part2"]["cue_card"]["points"] and s["part3"]["questions"]
    assert s["part2"]["prep_seconds"] == 60 and s["part2"]["max_speaking_seconds"] == 120


def test_generate_endpoint(client):
    r = client.post("/api/speaking/generate", json={"user_id": "u_1", "topic": "food", "seed": 3})
    assert r.status_code == 200
    assert r.json["part1"]["topic"] == "food"


def test_submit_requires_words_or_transcript(client):
    r = client.post("/api/speaking/submit", json={"user_id": "u_1", "session_id": "s_x"})
    assert r.status_code == 422


def test_submit_with_planner_mocked(client, monkeypatch):
    sent = []

    def fake_emit(event):
        sent.append(event)
        return {"status_code": 201, "status": "accepted"}

    monkeypatch.setattr("app.modules.speaking.routes.emit_attempt_event", fake_emit)
    r = client.post(
        "/api/speaking/submit",
        json={
            "user_id": "u_1",
            "session_id": "s_sp1",
            "transcript": "I think technology is useful because it saves time um and money",
            "duration_sec": 12,
        },
    )
    assert r.status_code == 200
    assert set(r.json["criteria"]) == {"fc", "lr", "gra", "pr"}
    assert len(sent) == 1  # exactly one attempt event
    assert sent[0].skill == "speaking" and sent[0].items == []


def test_submit_reaches_real_planner(client):
    """Integration: needs the planner /api/planner/events endpoint to exist (M4 or local mock)."""
    r = client.post(
        "/api/speaking/submit",
        json={
            "user_id": "u_1",
            "session_id": "s_sp2",
            "transcript": "My hometown is a quiet city although it has grown a lot recently",
            "duration_sec": 10,
        },
    )
    assert r.status_code == 200
    assert r.json["planner"]["status"] == "accepted"


def test_module_type_follows_the_contract(client):
    body = {"user_id": "u_1", "session_id": "s_gt", "transcript": "I like my town"}
    good = client.post("/api/speaking/submit", json=body | {"module_type": "general_training"})
    assert good.status_code == 200
    bad = client.post("/api/speaking/submit", json=body | {"module_type": "general"})
    assert bad.status_code == 422


def test_browser_needs_a_login(browser):
    for path in ("generate", "submit", "transcribe"):
        assert browser.post(f"/api/speaking/{path}", json={"user_id": "u_1"}).status_code == 401


def test_student_cannot_submit_for_another(browser, auth_headers):
    body = {"user_id": "u_1", "session_id": "s_x", "transcript": "I like my town"}
    resp = browser.post("/api/speaking/submit", json=body, headers=auth_headers)
    assert resp.status_code == 403


def test_planned_session_can_be_opened_later(client, browser, auth_headers):
    request = {"user_id": "u_1", "planned_task_id": "t_1", "sub_skill": "speaking.fc"}
    made = client.post("/api/speaking/generate", json=request).json
    path = f"/api/speaking/content/{made['content_id']}"
    assert client.get(f"{path}?user_id=u_1").json == made
    assert made["planned_task_id"] == "t_1"
    assert browser.get(path, headers=auth_headers).status_code == 404  # someone else's
