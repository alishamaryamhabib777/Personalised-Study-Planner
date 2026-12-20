import io
import json
import wave

import pytest
from fakes import FakeLlm, assert_hides_answers, check_sample, post, use

from app.modules.listening import generator as listening
from app.modules.listening.script import Script, find_turn
from app.modules.reading_listening.schemas import GenerateSettings


@pytest.mark.parametrize("section", [1, 4])
def test_sample_sets(section):
    path = listening.HERE / "samples" / f"section_{section}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    script = Script.model_validate(data["script"])
    rows = data["questions"]
    check_sample("listening", rows, script.source())
    assert all(find_turn(script.turns, q["evidence_sentence"]) is not None for q in rows)
    assert {q["type"] for q in rows} == set(listening.SECTIONS[section].types)


def test_answers_are_never_in_the_reply(client):
    assert_hides_answers(client, "listening")


def test_map_questions_are_substituted_with_a_notice(client):
    body = post(client, "listening", sub_skill="listening.map_plan_completion").get_json()
    assert {q["sub_skill"] for q in body["questions"]} == {"listening.note_completion"}
    assert "not available yet" in body["notice"]


def test_listening_sections(client):
    for sub_skill, section in (("form_completion", 1), ("note_completion", 4)):
        body = post(client, "listening", sub_skill=f"listening.{sub_skill}").get_json()
        assert body["section"] == section
        assert body["has_audio"] is False and body["browser_script"]
    assert post(client, "listening", section=2).status_code == 502


class FakeVoice:
    def speak(self, text, voice):
        return b"\x01\x00" * 16000  # one second


def test_listening_audio_and_timestamps(client, browser, auth_headers, monkeypatch):
    monkeypatch.setattr(listening, "get_synthesizer", lambda: FakeVoice())
    body = post(client, "listening", section=1).get_json()
    assert body["has_audio"] and "browser_script" not in body
    url = f"/api/listening/audio/{body['content_id']}"
    audio = client.get(f"{url}?user_id=u_1")
    with wave.open(io.BytesIO(audio.data)) as wav:
        assert wav.getnframes() == int(27 * 1.5 * 16000)  # 27 turns, each with a pause
    assert browser.get(url).status_code == 401
    assert browser.get(url, headers=auth_headers).status_code == 404  # someone else's

    result = client.post(
        "/api/listening/submit",
        json={
            "user_id": "u_1",
            "content_id": body["content_id"],
            "session_id": body["session_id"],
            "answers": {},
            "duration_sec": 60,
        },
    ).get_json()
    starts = [q["start_sec"] for q in result["questions"]]
    assert starts == sorted(starts)
    assert starts[0] == 3 * 1.5  # "Daniel Marsden" is the fourth turn
    assert result["transcript"][3]["start_sec"] == starts[0]


def test_generated_listening(client, monkeypatch):
    script = {
        "title": "Trip",
        "speakers": [{"name": "Ann", "gender": "female", "accent": "british"}],
        "turns": [{"speaker": "Ann", "text": f"Stop {i} is at place{i}."} for i in range(5)],
    }
    drafts = [
        {
            "question": f"Stop {i}: ______",
            "answer_key": f"place{i}",
            "evidence_sentence": f"Stop {i} is at place{i}.",
            "difficulty": 0.4,
        }
        for i in (3, 0, 2)
    ]
    use(monkeypatch, listening, FakeLlm(script, drafts))
    body = post(
        client, "listening", sub_skill="listening.note_completion", question_count=3
    ).get_json()
    # In the order the answers are heard.
    assert [q["question"] for q in body["questions"]] == [f"Stop {i}: ______" for i in (0, 2, 3)]


def _script(words):
    return {
        "title": "Trip",
        "speakers": [{"name": "Ann", "gender": "female", "accent": "british"}],
        "turns": [{"speaker": "Ann", "text": " ".join(["word"] * words)}],
    }


class ScriptLlm:
    """Writes one script after another, with these word counts."""

    def __init__(self, *lengths):
        self.lengths = list(lengths)
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return json.dumps(_script(self.lengths.pop(0)))


def test_audio_length_sets_the_script_length():
    settings = GenerateSettings(audio_seconds=120)
    llm = ScriptLlm(100, 310)
    script = listening._write_script(llm, 1, settings, seconds=120, facts=8)
    assert script.word_count() == 310
    assert "about 120 seconds" in llm.prompts[0] and "had 100 words" in llm.prompts[1]


def test_the_closest_script_is_used_if_none_fits():
    llm = ScriptLlm(100, 250, 390)
    script = listening._write_script(llm, 1, GenerateSettings(), seconds=120, facts=8)
    assert script.word_count() == 250


def test_audio_length_setting(client):
    body = post(client, "listening", audio_seconds=60).get_json()
    assert len(body["questions"]) == 4
    assert "fixed length" in body["notice"]
    for seconds in (29, 361):
        assert post(client, "listening", audio_seconds=seconds).status_code == 400


def test_content_belongs_to_its_skill(client):
    content_id = post(client, "reading").get_json()["content_id"]
    resp = client.get(f"/api/listening/content/{content_id}?user_id=u_1")
    assert resp.status_code == 404
