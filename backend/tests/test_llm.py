from types import SimpleNamespace

import pytest

from app.llm import get_chat_model
from app.modules.speaking.llm import _text, get_llm


def _configure_google(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "google")
    monkeypatch.setenv("LLM_MODEL", "gemini-test")
    monkeypatch.setenv("GOOGLE_API_KEY", "not-a-real-key")


def test_no_provider_means_no_model():
    assert get_chat_model() is None


def test_unknown_provider_is_an_error(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "other")
    with pytest.raises(RuntimeError):
        get_chat_model()


def test_google_provider(monkeypatch):
    google = pytest.importorskip("langchain_google_genai")
    _configure_google(monkeypatch)
    assert isinstance(get_chat_model(), google.ChatGoogleGenerativeAI)
    assert isinstance(get_llm(), google.ChatGoogleGenerativeAI)


def test_speaking_reads_a_reply_made_of_blocks():
    reply = SimpleNamespace(content=[{"type": "text", "text": "Hello "}, {"text": "there"}])
    assert _text(reply) == "Hello there"
