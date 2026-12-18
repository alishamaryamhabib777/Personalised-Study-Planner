"""Speech-to-text with word timestamps. Provider chosen by env var SPEAKING_STT_PROVIDER:

  whisper  -> OpenAI Whisper API (needs `pip install openai` and OPENAI_API_KEY).
              No word confidences.
  google   -> Google Speech-to-Text (needs `pip install google-cloud-speech` and GCP credentials).
              Gives word confidences (used as the pronunciation proxy).
  (unset)  -> raises SttNotConfigured; the API answers 501 and the UI falls back to typed text.

Returns a list of {"word", "start", "end", "confidence"} (seconds). UNTESTED against the real
services (needs keys): try it with a short recording first. Audio goes to Cloud Storage in
production, never into the repo.
"""

import os
from typing import Any


class SttNotConfigured(RuntimeError):
    pass


def transcribe(audio: bytes, filename: str = "audio.webm") -> list[dict[str, Any]]:
    provider = os.getenv("SPEAKING_STT_PROVIDER", "").lower()
    if provider == "whisper":
        return _whisper(audio, filename)
    if provider == "google":
        return _google(audio)
    raise SttNotConfigured("Set SPEAKING_STT_PROVIDER to 'whisper' or 'google' and add its key.")


def _whisper(audio: bytes, filename: str) -> list[dict[str, Any]]:
    from openai import OpenAI  # imported lazily so the package is optional

    client = OpenAI()  # reads OPENAI_API_KEY
    resp = client.audio.transcriptions.create(
        model="whisper-1",
        file=(filename, audio),
        response_format="verbose_json",
        timestamp_granularities=["word"],
    )
    return [
        {"word": w.word, "start": float(w.start), "end": float(w.end), "confidence": None}
        for w in (resp.words or [])
    ]


def _google(audio: bytes) -> list[dict[str, Any]]:
    from google.cloud import speech  # imported lazily

    client = speech.SpeechClient()
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.WEBM_OPUS,  # browser MediaRecorder default
        sample_rate_hertz=48000,
        language_code="en-GB",
        enable_word_time_offsets=True,
        enable_word_confidence=True,
    )
    op = client.long_running_recognize(config=config, audio=speech.RecognitionAudio(content=audio))
    response = op.result(timeout=180)
    words: list[dict[str, Any]] = []
    for result in response.results:
        for w in result.alternatives[0].words:
            words.append(
                {
                    "word": w.word,
                    "start": w.start_time.total_seconds(),
                    "end": w.end_time.total_seconds(),
                    "confidence": float(w.confidence),
                }
            )
    return words
