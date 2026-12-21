from types import SimpleNamespace

from app.modules.writing.generator import build_prompt
from app.modules.writing.llm_utils import response_text
from app.modules.writing.schemas import GenerateRequest
from app.modules.writing.scorer import score_essay


def test_response_text_extracts_gemini_text_blocks():
    reply = SimpleNamespace(
        content=[
            {"type": "text", "text": "first block"},
            {"type": "image", "data": "ignored"},
            {"type": "text", "text": "second block"},
        ]
    )

    assert response_text(reply) == "first block\nsecond block"


def test_task2_prompt_is_generated_from_gemini_blocks(monkeypatch):
    class FakeModel:
        def invoke(self, _prompt):
            return SimpleNamespace(
                content=[
                    {
                        "type": "text",
                        "text": '{"prompt":"Should cities restrict private cars?",'
                        '"topic":"urban transport"}',
                    }
                ]
            )

    monkeypatch.setattr("app.modules.writing.generator.get_chat_model", lambda **_: FakeModel())
    settings = GenerateRequest(task=2, essay_type="opinion", topic="urban transport")

    result = build_prompt(settings)

    assert result["prompt"] == "Should cities restrict private cars?"
    assert result["topic"] == "urban transport"
    assert result["essay_type"] == "opinion"


def test_scorer_reads_gemini_json_text_blocks(monkeypatch):
    class FakeModel:
        def invoke(self, _prompt):
            return SimpleNamespace(
                content=[
                    {"type": "text", "text": '{"tr":6.5,"cc":6,"lr":6.5,'},
                    {"type": "text", "text": '"gra":6}'},
                ]
            )

    monkeypatch.setattr("app.modules.writing.scorer.get_chat_model", lambda **_: FakeModel())

    result = score_essay("A short essay with a few sentences. It has a clear point.", 2)

    assert result["criteria"] == {"tr": 6.5, "cc": 6.0, "lr": 6.5, "gra": 6.0}
