"""M4 Study Planner — owner: Tahreem. Contract: docs/integration-contract.md.

Consumes attempt events from M1-M3 and calls their /generate endpoints.
"""

from flask import jsonify
from flask_jwt_extended import jwt_required

from . import bp


@bp.get("/ping")
def ping():
    return jsonify({"module": "planner", "status": "alive"})


@bp.post("/onboarding")
@jwt_required()
def onboarding():
    """Save goals (module type, target bands, exam date, minutes/day)
    and start the diagnostic.

    TODO(M4): learner_goals writes + diagnostic assembly.
    """
    return jsonify({"error": "not implemented"}), 501


@bp.post("/events")
@jwt_required()
def events():
    """Receive an attempt event and run the agent graph.

    TODO(M4): validate -> attempts write -> supervisor -> re-planner.
    Event format: docs/integration-contract.md
    """
    return jsonify({"error": "not implemented"}), 501


@bp.get("/today")
@jwt_required()
def today():
    """Today's tasks with 'why this task' reasons. TODO(M4)."""
    return jsonify({"error": "not implemented"}), 501


@bp.get("/progress")
@jwt_required()
def progress():
    """Band trajectory + criterion breakdown for the dashboard. TODO(M4)."""
    return jsonify({"error": "not implemented"}), 501
