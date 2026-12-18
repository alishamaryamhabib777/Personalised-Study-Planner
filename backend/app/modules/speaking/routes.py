import json
from dataclasses import asdict
from datetime import UTC, datetime

from flask import Blueprint, jsonify, request
from pydantic import ValidationError

from ...extensions import db
from ...identity import current_user_id
from ...models import User
from ...models.content import ContentItem
from ...schemas import AttemptEvent
from .analysis import Token, analyze, tokens_from_transcript
from .band import predict
from .bank import build_session
from .events import emit_attempt_event
from .llm import model_answer
from .schemas import GenerateRequest, SubmitRequest
from .stt import SttNotConfigured, transcribe

bp = Blueprint("speaking", __name__)


def _invalid(error: ValidationError):
    details = json.loads(error.json(include_url=False, include_context=False))
    return jsonify(error="invalid request", details=details), 422


def _session_json(item: ContentItem) -> dict:
    return {
        "content_id": item.id,
        "module_type": item.module_type,
        "planned_task_id": item.planned_task_id,
        **item.payload,
    }


@bp.post("/generate")
def generate():
    """Build a session and save it, so a planned task can open it later."""
    user_id = current_user_id()
    if db.session.get(User, user_id) is None:
        return jsonify(error="unknown user"), 404
    settings = request.get_json(silent=True) or {}
    try:
        wanted = GenerateRequest.model_validate(settings)
    except ValidationError as e:
        return _invalid(e)
    item = ContentItem(
        user_id=user_id,
        skill="speaking",
        type="exam",
        module_type=wanted.module_type,
        payload=build_session(settings),
        answer_key={},
        difficulty=wanted.difficulty,
        sub_skills=[f"speaking.{code}" for code in ("fc", "lr", "gra", "pr")],
        planned_task_id=wanted.planned_task_id,
    )
    db.session.add(item)
    db.session.commit()
    return jsonify(_session_json(item))


@bp.get("/content/<content_id>")
def content(content_id: str):
    """Open a session made earlier, e.g. overnight by the planner."""
    user_id = current_user_id()
    item = db.session.get(ContentItem, content_id)
    if item is None or item.user_id != user_id or item.skill != "speaking":
        return jsonify(error="content not found"), 404
    return jsonify(_session_json(item))


@bp.post("/submit")
def submit():
    user_id = current_user_id()
    try:
        body = SubmitRequest.model_validate(request.get_json(force=True))
    except ValidationError as e:
        return _invalid(e)

    if body.words:
        tokens = [Token(w.word, w.start, w.end, w.confidence) for w in body.words]
        transcript = " ".join(w.word for w in body.words)
    else:
        transcript = body.transcript or ""
        tokens = tokens_from_transcript(transcript)

    features, marks = analyze(tokens, body.duration_sec)
    result = predict(features, transcript)

    event = AttemptEvent(
        user_id=user_id,
        session_id=body.session_id,
        skill="speaking",
        module_type=body.module_type,
        completed_at=datetime.now(UTC),
        duration_sec=int(features.duration_sec or body.duration_sec or 0),
        band=result["overall"],
        criteria=result["criteria"],
        items=[],
        error_tags=result["error_tags"],
        planned_task_id=body.planned_task_id,
    )
    planner = emit_attempt_event(event)  # exactly one event, before returning success
    if planner.get("status_code", 500) >= 400:
        return jsonify(error="planner rejected the attempt event", planner=planner), 502

    return jsonify(
        band=result["overall"],
        criteria=result["criteria"],
        feedback=result["feedback"],
        error_tags=result["error_tags"],
        features=asdict(features),
        highlighted_transcript=marks,
        model_answer=model_answer(body.question) if body.question else None,
        planner=planner,
    )


@bp.post("/transcribe")
def transcribe_audio():
    """multipart/form-data with an `audio` file -> word timestamps for /submit."""
    current_user_id()
    file = request.files.get("audio")
    if file is None:
        return jsonify(error="send the recording as form field 'audio'"), 400
    try:
        words = transcribe(file.read(), file.filename or "audio.webm")
    except SttNotConfigured as exc:
        return jsonify(error=str(exc)), 501
    except Exception as exc:  # noqa: BLE001 - provider/network failures
        return jsonify(error=f"speech-to-text failed: {exc}"), 502
    return jsonify(words=words)
