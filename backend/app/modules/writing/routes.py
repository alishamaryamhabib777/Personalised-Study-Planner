"""M2 Writing — owner: Alisha. Contract: docs/integration-contract.md.

Attempts emit ``criteria`` events (items=[]): tr, cc, lr, gra.
"""

from flask import jsonify, request
from flask_jwt_extended import jwt_required

from . import bp


@bp.get("/ping")
def ping():
    return jsonify({"module": "writing", "status": "alive"})


@bp.post("/generate")
@jwt_required()
def generate():
    """Generate a Task 1 / Task 2 prompt.

    TODO(M2): synthetic data -> matplotlib chart (Academic T1) /
    letter prompts (GT T1) / essay prompts by type (T2).
    Settings example: {"task": 1|2, "chart": "line|bar|pie",
    "essay_type": "opinion|discussion|...", "module_type": "academic"}
    """
    settings = request.get_json(silent=True) or {}
    return jsonify({"error": "not implemented", "settings": settings}), 501


@bp.post("/submit")
@jwt_required()
def submit():
    """Score an essay on the four criteria; emit one attempt event.

    TODO(M2): rubric scorer (median of 3) -> sentence-level feedback
    -> POST /api/planner/events.
    """
    return jsonify({"error": "not implemented"}), 501
