"""Record and replay the outside services, for demos where the internet is unreliable.

DEMO_MODE=record  every LLM, text-to-speech and speech-to-text call goes out as usual and
                  its answer is saved under backend/demo_cache/.
DEMO_MODE=replay  nothing goes out. Answers come from the saved ones after a short,
                  realistic delay. When nothing saved fits, the call fails and the module's
                  own offline fallback takes over, as it would without an LLM.
(unset)           normal behaviour.

Matching: the same prompt gets its saved answer, so multi-step generation (passage, then
questions about it, then the check) replays as one consistent run. A new prompt gets the
answer of the most similar saved prompt from the same caller, but only when the prompts
are mostly the same template; a prompt about the student's own essay never matches one
about another essay, so marking falls back to the rule-based scorer.
"""

import hashlib
import inspect
import json
import os
import random
import re
import threading
import time
from pathlib import Path
from typing import Any

CACHE = Path(__file__).resolve().parent.parent / "demo_cache"
_lock = threading.Lock()


def mode() -> str:
    return os.getenv("DEMO_MODE", "").strip().lower()


def _wait(low: float = 2.0, high: float = 5.0) -> None:
    time.sleep(random.uniform(low, high))


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _append(name: str, row: dict[str, Any]) -> None:
    CACHE.mkdir(exist_ok=True)
    with _lock, (CACHE / name).open("a", encoding="utf-8") as file:
        file.write(json.dumps(row) + "\n")


def _rows(name: str) -> list[dict[str, Any]]:
    path = CACHE / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


# ---- LLM ---------------------------------------------------------------------------------


def _prompt_text(prompt: Any) -> str:
    if isinstance(prompt, str):
        return prompt
    if isinstance(prompt, list):
        return "\n".join(str(getattr(m, "content", m)) for m in prompt)
    return str(getattr(prompt, "content", prompt))


def _reply_text(reply: Any) -> str:
    content = getattr(reply, "content", reply)
    if isinstance(content, list):
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    return str(content)


def _caller() -> str:
    for frame in inspect.stack()[2:]:
        module = frame.frame.f_globals.get("__name__", "")
        if module.startswith("app.") and module != __name__:
            return f"{module}.{frame.function}"
    return "unknown"


class CachedModel:
    """Stands in for a LangChain chat model; only invoke() is used in this app."""

    def __init__(self, real: Any | None) -> None:
        self._real = real

    def invoke(self, input: Any) -> Any:
        from langchain_core.messages import AIMessage

        prompt = _prompt_text(input)
        caller = _caller()
        if mode() == "record":
            if self._real is None:
                raise RuntimeError("DEMO_MODE=record needs a configured LLM")
            text = _reply_text(self._real.invoke(input))
            _append(
                "llm.jsonl",
                {"caller": caller, "hash": _hash(prompt), "prompt": prompt, "reply": text},
            )
            return AIMessage(content=text)

        rows = _rows("llm.jsonl")
        exact = [r for r in rows if r["hash"] == _hash(prompt)]
        if exact:
            _wait()
            return AIMessage(content=random.choice(exact)["reply"])
        words = _words(prompt)
        best, best_score = None, 0.0
        for row in rows:
            if row["caller"] != caller:
                continue
            other = _words(row["prompt"])
            score = len(words & other) / max(1, len(words | other))
            if score > best_score or (score == best_score and random.random() < 0.5):
                best, best_score = row, score
        if best is None or best_score < 0.6:
            _wait(0.5, 1.5)
            raise RuntimeError("No saved answer fits this request (offline demo)")
        _wait()
        return AIMessage(content=best["reply"])


def wrap_llm(real: Any | None) -> Any | None:
    if mode() == "record":
        return CachedModel(real) if real is not None else None
    if mode() == "replay":
        # Reading and Listening were not recorded in full: use their built-in sample sets.
        callers = {f.frame.f_globals.get("__name__", "") for f in inspect.stack()}
        if callers & {"app.modules.reading.generator", "app.modules.listening.generator"}:
            return None
        return CachedModel(None)
    return real


# ---- text-to-speech ----------------------------------------------------------------------


class CachedSynthesizer:
    def __init__(self, real: Any | None) -> None:
        self._real = real

    def speak(self, text: str, voice: str) -> bytes:
        path = CACHE / "tts" / f"{_hash(voice + '|' + text)}.pcm"
        if mode() == "record":
            audio = self._real.speak(text, voice)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(audio)
            return audio
        if path.exists():
            time.sleep(0.2)
            return path.read_bytes()
        raise RuntimeError("No saved audio for this script (offline demo)")


def wrap_synthesizer(real: Any | None) -> Any | None:
    if mode() == "record":
        return CachedSynthesizer(real) if real is not None else None
    if mode() == "replay":
        # Listening uses its built-in sample sets, which come with their own audio.
        return None
    return real


# ---- speech-to-text ----------------------------------------------------------------------


def record_transcript(words: list[dict[str, Any]]) -> None:
    if mode() == "record" and words:
        _append("stt.jsonl", {"words": words})


def replay_transcript() -> list[dict[str, Any]] | None:
    if mode() != "replay":
        return None
    rows = _rows("stt.jsonl")
    _wait(1.5, 3.0)
    if rows:
        return random.choice(rows)["words"]
    return _spoken(random.choice(_ANSWERS))


_ANSWERS = [
    "Well, I would say that I really enjoy living in my hometown, because it is quite "
    "peaceful and the people are very friendly. Um, there are a lot of parks near my house, "
    "so I often go for a walk in the evening with my family. However, the traffic can be "
    "a bit of a problem, especially in the mornings, so I usually try to leave early.",
    "To be honest, I think technology has changed the way we communicate quite a lot. "
    "For example, most young people prefer sending messages rather than calling, which is "
    "faster but, you know, sometimes less personal. On the other hand, it helps us stay in "
    "touch with friends who live abroad, and I think that is a huge advantage.",
    "I would like to describe a trip I took with my friends last summer. We went to the "
    "mountains in the north of the country, and we stayed there for about five days. "
    "The scenery was absolutely beautiful, and we spent most of our time hiking and "
    "taking photos. What made it really memorable was that we cooked our own food every "
    "evening and talked until late at night.",
]


def _spoken(text: str) -> list[dict[str, Any]]:
    """Word timings for a built-in answer, at a natural speaking pace with short pauses."""
    words, clock = [], 0.4
    for word in text.split():
        length = 0.18 + 0.045 * len(word)
        words.append(
            {
                "word": word,
                "start": round(clock, 2),
                "end": round(clock + length, 2),
                "confidence": round(random.uniform(0.82, 0.97), 2),
            }
        )
        clock += length + (0.55 if word.endswith((",", ".")) else 0.08)
    return words
