"""The shared LangChain chat model, chosen by environment variables.

LLM_PROVIDER=google|openai|anthropic, LLM_MODEL, and the provider's API key.
Install the matching package: langchain-google-genai, langchain-openai or langchain-anthropic.
"""

import os
from typing import Any, Protocol


class ChatModel(Protocol):
    """Any LangChain chat model; only invoke() is used."""

    def invoke(self, input: Any) -> Any: ...


def get_chat_model(temperature: float = 0.7) -> ChatModel | None:
    """None when no LLM is configured. A half-finished configuration raises."""
    from app import demo_cache

    if demo_cache.mode() == "replay":
        return demo_cache.wrap_llm(None)
    return demo_cache.wrap_llm(_real_model(temperature))


def _real_model(temperature: float) -> ChatModel | None:
    provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    if not provider:
        return None
    model = os.getenv("LLM_MODEL", "").strip()
    if provider not in {"google", "gemini", "openai", "anthropic"}:
        raise RuntimeError("LLM_PROVIDER must be 'google', 'openai' or 'anthropic'")
    if not model:
        raise RuntimeError("LLM_PROVIDER is set but LLM_MODEL is empty")
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=model, temperature=temperature)
    if provider in {"google", "gemini"}:
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GOOGLE_API_KEY or GEMINI_API_KEY is required for Gemini")
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model,
            temperature=temperature,
            google_api_key=api_key,
        )
    from langchain_anthropic import ChatAnthropic

    return ChatAnthropic(model=model, temperature=temperature, max_tokens=8000)
