"""LLM judge + band-8 model answer via LangChain. Everything degrades to None without a key.

Env: LLM_PROVIDER=google|openai|anthropic, the provider's API key, and LLM_MODEL (required
for google and anthropic; defaults to gpt-4o-mini for openai). Install only what you use:
  pip install langchain-google-genai, langchain-openai or langchain-anthropic
"""

import json
import math
import os
import re
from typing import Any

from .analysis import Features


def _round_half(x: float) -> float:
    return math.floor(x * 2 + 0.5) / 2


def get_llm() -> Any | None:
    from app import demo_cache

    if demo_cache.mode() == "replay":
        return demo_cache.wrap_llm(None)
    return demo_cache.wrap_llm(_real_llm())


def _real_llm() -> Any | None:
    provider = os.getenv("LLM_PROVIDER", "").lower()
    model = os.getenv("LLM_MODEL", "")
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    try:
        if provider in {"google", "gemini"} and api_key and model:
            from langchain_google_genai import ChatGoogleGenerativeAI

            return ChatGoogleGenerativeAI(model=model, temperature=0, google_api_key=api_key)
        if provider == "openai" and os.getenv("OPENAI_API_KEY"):
            from langchain_openai import ChatOpenAI

            return ChatOpenAI(model=model or "gpt-4o-mini", temperature=0)
        if provider == "anthropic" and os.getenv("ANTHROPIC_API_KEY") and model:
            from langchain_anthropic import ChatAnthropic

            return ChatAnthropic(model=model, temperature=0)
    except ImportError:
        return None
    return None


def parse_judgment(text: str) -> dict[str, float] | None:
    """Pull {"fc","lr","gra"} half-step bands out of the model's reply. Pure, unit-tested."""
    match = re.search(r"\{.*\}", re.sub(r"```(?:json)?", "", text), re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    out: dict[str, float] = {}
    for key in ("fc", "lr", "gra"):
        v = data.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 9:
            out[key] = _round_half(float(v))
    return out or None


def _text(reply: Any) -> str:
    content = getattr(reply, "content", reply)
    if isinstance(content, list):  # Gemini can return a list of blocks
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    return str(content)


def llm_judge(transcript: str, features: Features) -> dict[str, float] | None:
    """Judge fluency/coherence, lexis and grammar from the transcript.
    Pronunciation is NOT judged here (text cannot show it): it stays the measured proxy."""
    llm = get_llm()
    if llm is None or not transcript.strip():
        return None
    prompt = (
        "You are a strict IELTS Speaking examiner using the public band descriptors. "
        "Score this spoken transcript (speech-to-text, no punctuation) for Fluency and "
        "Coherence (fc), Lexical Resource (lr) and Grammatical Range and Accuracy (gra). "
        "Bands are 0-9 in 0.5 steps. Reply with ONLY JSON like "
        '{"fc": 6.5, "lr": 6.0, "gra": 6.0}.\n'
        f"Measured: {features.fillers} fillers, {features.pauses_over_1s} pauses over 1s, "
        f"{features.wpm} words/min.\n\nTranscript:\n{transcript}"
    )
    try:
        return parse_judgment(_text(llm.invoke(prompt)))
    except Exception:  # noqa: BLE001 - never let the LLM break scoring
        return None


def model_answer(question: str) -> str | None:
    """Band-8 model answer for the question, shown next to the student's transcript."""
    llm = get_llm()
    if llm is None or not question.strip():
        return None
    prompt = (
        "Write a natural spoken answer (about 120 words, no bullet points) to this IELTS "
        f"Speaking question that would score Band 8:\n{question}"
    )
    try:
        return _text(llm.invoke(prompt)).strip() or None
    except Exception:  # noqa: BLE001
        return None
