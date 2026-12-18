import io

from app.modules.speaking.llm import get_llm, llm_judge, parse_judgment


def test_parse_judgment_plain_and_fenced():
    assert parse_judgment('{"fc": 6.5, "lr": 6, "gra": 5.5}') == {"fc": 6.5, "lr": 6.0, "gra": 5.5}
    assert parse_judgment('```json\n{"fc": 7.2, "lr": 6.0}\n```') == {"fc": 7.0, "lr": 6.0}


def test_parse_judgment_rejects_garbage():
    assert parse_judgment("no json here") is None
    assert parse_judgment('{"fc": 12, "lr": "high"}') is None


def test_no_llm_without_env(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert get_llm() is None
    assert llm_judge("some words", None) is None  # type: ignore[arg-type]


def test_transcribe_requires_file(client):
    assert client.post("/api/speaking/transcribe?user_id=u_1").status_code == 400


def test_transcribe_501_when_not_configured(client, monkeypatch):
    monkeypatch.delenv("SPEAKING_STT_PROVIDER", raising=False)
    r = client.post(
        "/api/speaking/transcribe?user_id=u_1",
        data={"audio": (io.BytesIO(b"x"), "a.webm")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 501
