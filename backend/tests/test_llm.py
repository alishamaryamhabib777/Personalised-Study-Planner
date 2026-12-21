import sys
from types import ModuleType, SimpleNamespace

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


def test_google_provider_uses_gemini_key(monkeypatch):
    created = {}

    class FakeGoogleChat:
        def __init__(self, **kwargs):
            created.update(kwargs)

    google_module = ModuleType("langchain_google_genai")
    google_module.ChatGoogleGenerativeAI = FakeGoogleChat
    monkeypatch.setitem(sys.modules, "langchain_google_genai", google_module)
    monkeypatch.setenv("LLM_PROVIDER", "google")
    monkeypatch.setenv("LLM_MODEL", "gemini-test")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    model = get_chat_model(temperature=0.2)

    assert isinstance(model, FakeGoogleChat)
    assert created == {
        "model": "gemini-test",
        "temperature": 0.2,
        "google_api_key": "test-key",
    }


def test_gemini_alias_accepts_gemini_api_key(monkeypatch):
    class FakeGoogleChat:
        def __init__(self, **kwargs):
            self.options = kwargs

    google_module = ModuleType("langchain_google_genai")
    google_module.ChatGoogleGenerativeAI = FakeGoogleChat
    monkeypatch.setitem(sys.modules, "langchain_google_genai", google_module)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "gemini-test")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    assert get_chat_model().options["google_api_key"] == "test-key"


def test_gemini_provider_requires_api_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "google")
    monkeypatch.setenv("LLM_MODEL", "gemini-test")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="GOOGLE_API_KEY or GEMINI_API_KEY"):
        get_chat_model()


def test_speaking_accepts_the_gemini_key_name(monkeypatch):
    pytest.importorskip("langchain_google_genai")
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "gemini-test")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    assert get_llm() is not None
