from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app import usage
from app.modules.listening import generator, tts
from app.modules.speaking import stt
from app.usage import ALLOWANCES, UsageLimitReached, reserve, settle, used

LIMITS = {name: a.limit for name, a in ALLOWANCES.items()}


def test_we_stop_before_the_free_allowance_ends():
    assert all(a.limit < a.free for a in ALLOWANCES.values())


def test_every_voice_is_wavenet():
    """Other voices have a smaller free allowance, or none."""
    names = [v for a in tts._VOICES.values() if isinstance(a, dict) for g in a.values() for v in g]
    assert names and all("-Wavenet-" in name for name in names)


@pytest.mark.parametrize("service", ALLOWANCES)
def test_the_limit_can_be_reached_but_not_passed(app, service):
    reserve(service, LIMITS[service] - 1)
    with pytest.raises(UsageLimitReached):
        reserve(service, 2)
    reserve(service, 1)
    assert used(service) == LIMITS[service]
    with pytest.raises(UsageLimitReached):
        reserve(service, 1)


def test_settle_replaces_the_reserved_amount(app):
    settle(reserve("stt", 305), 20)
    assert used("stt") == 20


def test_a_broken_counter_blocks_the_call(app, monkeypatch):
    def broken(*args):
        raise OSError("database is down")

    monkeypatch.setattr(usage, "_ensure_row", broken)
    with pytest.raises(UsageLimitReached):
        reserve("tts", 1)


def test_a_new_month_starts_from_zero(app, monkeypatch):
    monkeypatch.setattr(usage, "_today", lambda: date(2026, 12, 31))
    reserve("stt", LIMITS["stt"])
    assert usage.resets_on() == date(2027, 1, 1)
    monkeypatch.setattr(usage, "_today", lambda: date(2027, 1, 1))
    assert used("stt") == 0
    assert usage.resets_on() == date(2027, 2, 1)
    reserve("stt", 1)


class Voice:
    def __init__(self):
        self.calls = 0

    def speak(self, text, voice):
        self.calls += 1
        return b"\0\0" * 100


def test_listening_uses_the_browser_voice_when_used_up(app, client, monkeypatch):
    voice = Voice()
    monkeypatch.setattr(generator, "get_synthesizer", lambda: voice)
    first = client.post("/api/listening/generate", json={"user_id": "u_1"}).get_json()
    assert first["has_audio"] and voice.calls
    assert used("tts") == sum(len(t.text) for t in generator._sample(1)[0].turns)

    reserve("tts", LIMITS["tts"] - used("tts"))
    voice.calls = 0
    second = client.post("/api/listening/generate", json={"user_id": "u_1"})
    assert second.status_code == 201
    assert not second.get_json()["has_audio"] and second.get_json()["browser_script"]
    assert voice.calls == 0


@pytest.fixture()
def google_stt(monkeypatch):
    speech = pytest.importorskip("google.cloud.speech")
    google = SimpleNamespace(sent=[], billed=12.3, error=None)

    def response(text, is_final, billed=0):
        word = SimpleNamespace(
            word=text,
            start_time=timedelta(seconds=1),
            end_time=timedelta(seconds=1.5),
            confidence=0.9,
        )
        result = SimpleNamespace(is_final=is_final, alternatives=[SimpleNamespace(words=[word])])
        return SimpleNamespace(results=[result], total_billed_time=timedelta(seconds=billed))

    class FakeClient:
        def streaming_recognize(self, config, requests, timeout):
            google.sent.extend(r.audio_content for r in requests)
            if google.error:
                raise google.error
            return [response("helo", False), response("hello", True, google.billed)]

    monkeypatch.setattr(speech, "SpeechClient", FakeClient)
    monkeypatch.setenv("SPEAKING_STT_PROVIDER", "google")
    return google


def test_transcription_sends_small_chunks_and_counts_billed_time(app, google_stt):
    audio = b"x" * 60_000
    assert stt.transcribe(audio) == [{"word": "hello", "start": 1.0, "end": 1.5, "confidence": 0.9}]
    assert b"".join(google_stt.sent) == audio
    assert max(map(len, google_stt.sent)) <= 25_000
    assert used("stt") == 13


def test_a_failed_or_unbilled_transcription_stays_counted(app, google_stt):
    google_stt.billed = 0
    stt.transcribe(b"x")
    google_stt.error = OSError("network")
    with pytest.raises(OSError):
        stt.transcribe(b"x")
    assert used("stt") == 2 * stt.MAX_STREAM_SEC


def test_transcription_stops_if_the_longest_recording_would_not_fit(app, google_stt):
    reserve("stt", LIMITS["stt"] - stt.MAX_STREAM_SEC + 1)
    with pytest.raises(stt.SttNotConfigured):  # the API answers 501 and students type
        stt.transcribe(b"x")
    assert google_stt.sent == []


def test_usage_endpoint(browser, auth_headers, monkeypatch):
    assert browser.get("/api/usage").status_code == 401
    monkeypatch.setenv("TTS_PROVIDER", "google")
    body = browser.get("/api/usage", headers=auth_headers).get_json()
    assert body["services"]["tts"] == {
        "enabled": True,
        "used": 0,
        "limit": 3_600_000,
        "free": 4_000_000,
    }
    assert body["services"]["stt"]["enabled"] is False
