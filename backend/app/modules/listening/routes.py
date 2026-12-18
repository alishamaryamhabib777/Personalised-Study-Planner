"""M1 Listening — owner: Syed. Contract: docs/integration-contract.md.

Sections: everyday conversation, everyday monologue, academic discussion,
academic lecture. Attempts emit ``items[]`` events (criteria=null).
"""

import io

from flask import jsonify, send_file

from app.identity import current_user_id

from ..reading_listening.http import (
    api_errors,
    content_response,
    generate_response,
    submit_response,
)
from ..reading_listening.sessions import RequestError, load_content
from . import bp
from .audio import load_audio
from .generator import generate as generate_listening


@bp.get("/ping")
def ping():
    return jsonify({"module": "listening", "status": "alive"})


@bp.post("/generate")
@api_errors
def generate():
    """Make a recording and questions. The same optional settings as Reading, plus
    section (1-4)."""
    return generate_response("listening", generate_listening)


@bp.get("/content/<content_id>")
@api_errors
def content(content_id: str):
    """Open content that was generated earlier, e.g. overnight by the planner."""
    return content_response("listening", content_id)


@bp.get("/audio/<content_id>")
@api_errors
def audio(content_id: str):
    """The recording. An <audio> tag cannot send a login token, so the page
    fetches this and plays the blob."""
    item = load_content("listening", current_user_id(), content_id)
    name = item.answer_key.get("audio")
    wav = load_audio(name) if name else None
    if wav is None:
        raise RequestError("this content has no recording", 404)
    return send_file(io.BytesIO(wav), mimetype="audio/wav")


@bp.post("/submit")
@api_errors
def submit():
    """Score the answers and send one attempt event."""
    return submit_response("listening")
