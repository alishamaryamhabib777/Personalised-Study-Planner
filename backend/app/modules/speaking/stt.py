"""Speech-to-text with word timestamps. Provider chosen by env var SPEAKING_STT_PROVIDER:

  whisper  -> OpenAI Whisper API (needs `pip install openai` and OPENAI_API_KEY).
              No word confidences.
  google   -> Google Speech-to-Text (needs `pip install google-cloud-speech` and GCP credentials).
              Gives word confidences (used as the pronunciation proxy).
  (unset)  -> raises SttNotConfigured; the API answers 501 and the UI falls back to typed text.

Returns a list of {"word", "start", "end", "confidence"} (seconds). Google is tested with
recordings of up to two minutes; Whisper is UNTESTED against the real service. Audio
goes to Cloud Storage in production, never into the repo.
"""

import math
import os
from typing import Any

from app.usage import UsageLimitReached, reserve, settle

STREAM_CHUNK_BYTES = 15_000  # Google allows at most 25 KB per message
MAX_STREAM_SEC = 305  # Google ends a stream after about five minutes


class SttNotConfigured(RuntimeError):
    """Students type their answers instead."""


def transcribe(audio: bytes, filename: str = "audio.webm") -> list[dict[str, Any]]:
    from app import demo_cache

    replayed = demo_cache.replay_transcript()
    if replayed is not None:
        return replayed
    words = _transcribe(audio, filename)
    demo_cache.record_transcript(words)
    return words


def _transcribe(audio: bytes, filename: str) -> list[dict[str, Any]]:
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

    # Reserve the longest possible stream, because the file does not say how long it is.
    try:
        reservation = reserve("stt", MAX_STREAM_SEC)
    except UsageLimitReached as error:
        raise SttNotConfigured("This month's free speech-to-text is used up.") from error

    client = speech.SpeechClient()
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.WEBM_OPUS,  # browser MediaRecorder default
        sample_rate_hertz=48000,
        language_code="en-GB",
        enable_word_time_offsets=True,
        enable_word_confidence=True,
    )
    # Streaming, because a normal request refuses recordings of about a minute or more
    # unless they are in Cloud Storage. Part 2 answers last up to two minutes.
    chunks = (
        speech.StreamingRecognizeRequest(audio_content=audio[i : i + STREAM_CHUNK_BYTES])
        for i in range(0, len(audio), STREAM_CHUNK_BYTES)
    )
    responses = client.streaming_recognize(
        config=speech.StreamingRecognitionConfig(config=config), requests=chunks, timeout=180
    )
    words: list[dict[str, Any]] = []
    billed = 0.0
    for response in responses:
        billed = max(billed, response.total_billed_time.total_seconds())
        for result in response.results:
            if result.is_final and result.alternatives:
                words += [
                    {
                        "word": w.word,
                        "start": w.start_time.total_seconds(),
                        "end": w.end_time.total_seconds(),
                        "confidence": float(w.confidence),
                    }
                    for w in result.alternatives[0].words
                ]
    if billed:  # otherwise the whole reservation stays counted
        settle(reservation, math.ceil(billed))
    return words
