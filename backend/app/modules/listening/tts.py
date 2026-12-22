"""Text-to-speech. Set TTS_PROVIDER=google to turn it on (needs
google-cloud-texttospeech and GOOGLE_APPLICATION_CREDENTIALS)."""

import io
import json
import os
import wave
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from app.usage import reserve

from .script import Speaker, Turn

_VOICES = json.loads((Path(__file__).parent / "config" / "voices.json").read_text("utf-8"))
SAMPLE_RATE = 16000
BYTES_PER_SECOND = SAMPLE_RATE * 2  # 16-bit mono
PAUSE_SEC = 0.5


class Synthesizer(Protocol):
    def speak(self, text: str, voice: str) -> bytes:
        """16-bit mono PCM samples at SAMPLE_RATE."""
        ...


class GoogleSynthesizer:
    def __init__(self) -> None:
        from google.cloud import texttospeech  # optional package

        self._tts = texttospeech
        self._client = texttospeech.TextToSpeechClient()

    def speak(self, text: str, voice: str) -> bytes:
        tts = self._tts
        reply = self._client.synthesize_speech(
            input=tts.SynthesisInput(text=text),
            voice=tts.VoiceSelectionParams(language_code=voice[:5], name=voice),
            audio_config=tts.AudioConfig(
                audio_encoding=tts.AudioEncoding.LINEAR16, sample_rate_hertz=SAMPLE_RATE
            ),
        )
        with wave.open(io.BytesIO(reply.audio_content)) as wav:  # LINEAR16 has a WAV header
            return wav.readframes(wav.getnframes())


def get_synthesizer() -> Synthesizer | None:
    """None when no provider is configured."""
    from app import demo_cache

    if demo_cache.mode() == "replay":
        return demo_cache.wrap_synthesizer(None)
    return demo_cache.wrap_synthesizer(_real_synthesizer())


def _real_synthesizer() -> Synthesizer | None:
    provider = os.getenv("TTS_PROVIDER", "").strip().lower()
    if not provider:
        return None
    if provider != "google":
        raise RuntimeError("TTS_PROVIDER must be 'google'")
    return GoogleSynthesizer()


def choose_voices(speakers: Sequence[Speaker]) -> dict[str, str]:
    """A voice per speaker name; a second speaker of the same kind gets another one."""
    used: Counter[tuple[str, str]] = Counter()
    chosen = {}
    for s in speakers:
        voices = _VOICES[s.accent][s.gender]
        chosen[s.name] = voices[used[s.accent, s.gender] % len(voices)]
        used[s.accent, s.gender] += 1
    return chosen


@dataclass(frozen=True)
class Recording:
    wav: bytes
    times: list[tuple[float, float]]  # start and end of each turn, in seconds


def record(
    synthesizer: Synthesizer, speakers: Sequence[Speaker], turns: Sequence[Turn]
) -> Recording:
    """Voice each turn on its own, so we know exactly when each one starts.

    Raises UsageLimitReached, before any call, if the script does not fit in what
    is left of the free allowance."""
    reserve("tts", sum(len(turn.text) for turn in turns))
    voices = choose_voices(speakers)
    pause = b"\x00" * int(PAUSE_SEC * SAMPLE_RATE) * 2
    samples = bytearray()
    times = []
    for turn in turns:
        start = len(samples) / BYTES_PER_SECOND
        samples += synthesizer.speak(turn.text, voices[turn.speaker])
        times.append((round(start, 2), round(len(samples) / BYTES_PER_SECOND, 2)))
        samples += pause
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(bytes(samples))
    return Recording(buffer.getvalue(), times)
