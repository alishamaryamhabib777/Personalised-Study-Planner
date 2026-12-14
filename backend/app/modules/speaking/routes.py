import json
from dataclasses import asdict
from datetime import UTC, datetime

from flask import Blueprint, jsonify, request
from pydantic import ValidationError

from ...schemas import AttemptEvent
from .analysis import Token, analyze, tokens_from_transcript
from .band import predict
from .bank import build_session
from .events import emit_attempt_event
from .schemas import SubmitRequest

bp = Blueprint("speaking", __name__)


@bp.post("/generate")
def generate():
    settings = request.get_json(silent=True) or {}
    return jsonify(build_session(settings))


@bp.post("/submit")
def submit():
    try:
        body = SubmitRequest.model_validate(request.get_json(force=True))
    except ValidationError as e:
        details = json.loads(e.json(include_url=False, include_context=False))
        return jsonify(error="invalid request", details=details), 422

    if body.words:
        tokens = [Token(w.word, w.start, w.end, w.confidence) for w in body.words]
        transcript = " ".join(w.word for w in body.words)
    else:
        transcript = body.transcript or ""
        tokens = tokens_from_transcript(transcript)

    features, marks = analyze(tokens, body.duration_sec)
    result = predict(features, transcript)

    event = AttemptEvent(
        user_id=body.user_id,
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
        model_answer=None,  # TODO: LLM-written band-8 model answer for the same question
        planner=planner,
    )
