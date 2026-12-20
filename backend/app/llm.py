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
    provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    if not provider:
        return None
    model = os.getenv("LLM_MODEL", "").strip()
    if provider not in {"google", "openai", "anthropic"}:
        raise RuntimeError("LLM_PROVIDER must be 'google', 'openai' or 'anthropic'")
    if not model:
        raise RuntimeError("LLM_PROVIDER is set but LLM_MODEL is empty")
    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(model=model, temperature=temperature)
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=model, temperature=temperature)
    from langchain_anthropic import ChatAnthropic

    return ChatAnthropic(model=model, temperature=temperature, max_tokens=8000)
