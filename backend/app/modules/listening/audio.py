"""Where recordings are kept: a Cloud Storage bucket if AUDIO_BUCKET is set,
otherwise instance/generated_audio (development only, never committed)."""

import os
from pathlib import Path

from flask import current_app


def _blob(name: str):
    from google.cloud import storage  # optional package

    return storage.Client().bucket(os.environ["AUDIO_BUCKET"]).blob(f"listening/{name}")


def _local(name: str) -> Path:
    return Path(current_app.instance_path) / "generated_audio" / name


def save_audio(name: str, wav: bytes) -> None:
    if os.getenv("AUDIO_BUCKET"):
        _blob(name).upload_from_string(wav, content_type="audio/wav")
        return
    path = _local(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(wav)


def load_audio(name: str) -> bytes | None:
    if os.getenv("AUDIO_BUCKET"):
        blob = _blob(name)
        return blob.download_as_bytes() if blob.exists() else None
    path = _local(name)
    return path.read_bytes() if path.is_file() else None
