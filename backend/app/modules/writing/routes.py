"""M2 Writing — owner: Alisha. Contract: docs/integration-contract.md.

Attempts emit ``criteria`` events (items=[]): tr, cc, lr, gra.
"""

import json
from datetime import UTC, datetime
from uuid import uuid4

from flask import jsonify, request
from pydantic import ValidationError

from app.extensions import db
from app.identity import current_user_id
from app.models import User
from app.models.content import ContentItem
from app.schemas import AttemptEvent

from . import bp
from .events import emit_attempt_event
from .feedback import model_answer, revision_diff
from .generator import build_prompt
from .schemas import GenerateRequest, SubmitRequest
from .scorer import score_essay


def _invalid(error: ValidationError):
    details = json.loads(error.json(include_url=False, include_context=False))
    return jsonify(error="invalid request", details=details), 422


def _session_json(item: ContentItem) -> dict:
    return {
        "content_id": item.id,
        "module_type": item.module_type,
        "planned_task_id": item.planned_task_id,
        "session_id": item.payload.get("session_id", f"s_{item.id}"),
        **item.payload,
    }


@bp.get("/ping")
def ping():
    return jsonify({"module": "writing", "status": "alive"})


@bp.post("/generate")
def generate():
    """Generate a Task 1 or Task 2 prompt and save it for later opening."""
    user_id = current_user_id()
    if db.session.get(User, user_id) is None:
        return jsonify(error="unknown user"), 404
    try:
        wanted = GenerateRequest.model_validate(request.get_json(silent=True) or {})
    except ValidationError as error:
        return _invalid(error)

    payload = build_prompt(wanted)
    payload["session_id"] = f"s_{uuid4().hex}"
    item = ContentItem(
        user_id=user_id,
        skill="writing",
        type=f"task_{wanted.task}",
        module_type=wanted.module_type,
        payload=payload,
        answer_key=payload.pop("answer_key", {}),
        difficulty=wanted.difficulty,
        sub_skills=["writing.tr", "writing.cc", "writing.lr", "writing.gra"],
        planned_task_id=wanted.planned_task_id,
    )
    db.session.add(item)
    db.session.commit()
    return jsonify(_session_json(item))


@bp.get("/content/<content_id>")
def content(content_id: str):
    """Open a generated prompt made earlier, including by the overnight planner."""
    user_id = current_user_id()
    item = db.session.get(ContentItem, content_id)
    if item is None or item.user_id != user_id or item.skill != "writing":
        return jsonify(error="content not found"), 404
    return jsonify(_session_json(item))


@bp.post("/submit")
def submit():
    """Score an essay three ways and emit exactly one Writing attempt event."""
    user_id = current_user_id()
    try:
        body = SubmitRequest.model_validate(request.get_json(force=True))
    except ValidationError as error:
        return _invalid(error)

    task = 2
    prompt = ""
    if body.content_id:
        item = db.session.get(ContentItem, body.content_id)
        if item is not None and item.user_id == user_id and item.skill == "writing":
            task = int(item.payload.get("task", 2))
            prompt = item.payload.get("prompt", "")
            if body.planned_task_id is None:
                body.planned_task_id = item.planned_task_id
    if body.essay is None:
        return jsonify(error="provide 'essay'"), 422

    result = score_essay(body.essay, task, body.module_type)
    event = AttemptEvent(
        user_id=user_id,
        session_id=body.session_id,
        skill="writing",
        module_type=body.module_type,
        completed_at=datetime.now(UTC),
        duration_sec=body.duration_sec,
        band=result["band"],
        criteria=result["criteria"],
        items=[],
        error_tags=result["error_tags"],
        planned_task_id=body.planned_task_id,
    )
    planner = emit_attempt_event(event)
    if planner.get("status_code", 500) >= 400:
        return jsonify(error="planner rejected the attempt event", planner=planner), 502

    return jsonify(
        band=result["band"],
        criteria=result["criteria"],
        word_count=result["word_count"],
        minimum_words=result["minimum_words"],
        under_word_limit=result["under_word_limit"],
        sentence_feedback=result["sentence_feedback"],
        paragraph_structure=result["paragraph_structure"],
        repeated_words=result["repeated_words"],
        error_tags=result["error_tags"],
        model_answer=model_answer(prompt, task),
        revision_diff=revision_diff(
            body.previous_essay,
            body.previous_criteria,
            body.essay,
            result["criteria"],
        ),
        planner=planner,
    )
