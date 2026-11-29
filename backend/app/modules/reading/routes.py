"""M1 Reading — owner: Syed. Contract: docs/integration-contract.md.

Sub-skills look like ``reading.tfng``, ``reading.matching_headings``.
Attempts emit ``items[]`` events (criteria=null).
"""

from flask import jsonify, request
from flask_jwt_extended import jwt_required

from . import bp


@bp.get("/ping")
def ping():
    return jsonify({"module": "reading", "status": "alive"})


@bp.post("/generate")
@jwt_required()
def generate():
    """Generate a passage + question set from planner/student settings.

    TODO(M1): LLM passage chain -> question generator -> validator agent.
    Settings example: {"question_types": ["tfng"], "count": 8,
    "difficulty": 0.6, "topic": "science", "module_type": "academic"}
    """
    settings = request.get_json(silent=True) or {}
    return jsonify({"error": "not implemented", "settings": settings}), 501


@bp.post("/submit")
@jwt_required()
def submit():
    """Score an attempt against the answer key; emit one attempt event.

    TODO(M1): variant/word-limit checking -> raw->band via config table
    -> POST /api/planner/events.
    """
    return jsonify({"error": "not implemented"}), 501
