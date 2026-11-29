"""M3 Speaking — owner: Bisma. Contract: docs/integration-contract.md.

Attempts emit ``criteria`` events (items=[]): fc, lr, gra, pr (proposed
codes — pending week-2 sign-off).
"""

from flask import jsonify, request
from flask_jwt_extended import jwt_required

from . import bp


@bp.get("/ping")
def ping():
    return jsonify({"module": "speaking", "status": "alive"})


@bp.post("/generate")
@jwt_required()
def generate():
    """Generate a Part 1/2/3 speaking task (cue cards, question sets).

    TODO(M3): three-part simulator content + AI examiner voice.
    Settings example: {"part": 1|2|3, "topic": "...", "difficulty": 0.5}
    """
    settings = request.get_json(silent=True) or {}
    return jsonify({"error": "not implemented", "settings": settings}), 501


@bp.post("/submit")
@jwt_required()
def submit():
    """Score a recording; emit one attempt event.

    TODO(M3): STT w/ timestamps -> fluency/vocab/grammar/pron features
    -> LLM judge -> four-criterion bands -> POST /api/planner/events.
    """
    return jsonify({"error": "not implemented"}), 501
