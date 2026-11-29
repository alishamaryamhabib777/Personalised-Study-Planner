"""M1 Listening — owner: Syed. Contract: docs/integration-contract.md.

Sections: everyday conversation, everyday monologue, academic discussion,
academic lecture. Attempts emit ``items[]`` events (criteria=null).
"""

from flask import jsonify, request
from flask_jwt_extended import jwt_required

from . import bp


@bp.get("/ping")
def ping():
    return jsonify({"module": "listening", "status": "alive"})


@bp.post("/generate")
@jwt_required()
def generate():
    """Generate a section script + questions, then TTS the audio.

    TODO(M1): script chain -> question generator -> Google Cloud TTS
    (multi-speaker, GB/AU/NA accents) -> Cloud Storage URL + timestamps.
    Settings example: {"section": 1|2|3|4, "question_types": [...],
    "difficulty": 0.5}
    """
    settings = request.get_json(silent=True) or {}
    return jsonify({"error": "not implemented", "settings": settings}), 501


@bp.post("/submit")
@jwt_required()
def submit():
    """Score an attempt; emit one attempt event.

    TODO(M1): variant/word-limit checking -> raw->band via config table
    -> POST /api/planner/events.
    """
    return jsonify({"error": "not implemented"}), 501
