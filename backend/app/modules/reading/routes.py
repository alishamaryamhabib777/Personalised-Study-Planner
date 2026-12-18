"""M1 Reading — owner: Syed. Contract: docs/integration-contract.md.

Sub-skills look like ``reading.tfng``, ``reading.matching_headings``.
Attempts emit ``items[]`` events (criteria=null).
"""

import click
from flask import jsonify

from ..reading_listening.http import (
    api_errors,
    content_response,
    generate_response,
    submit_response,
)
from ..reading_listening.sessions import send_pending
from . import bp
from .generator import generate as generate_reading


@bp.get("/ping")
def ping():
    return jsonify({"module": "reading", "status": "alive"})


@bp.post("/generate")
@api_errors
def generate():
    """Make a passage and questions. All settings are optional: sub_skill or
    question_types, question_count, difficulty, topic, module_type, timed,
    planned_task_id."""
    return generate_response("reading", generate_reading)


@bp.get("/content/<content_id>")
@api_errors
def content(content_id: str):
    """Open content that was generated earlier, e.g. overnight by the planner."""
    return content_response("reading", content_id)


@bp.post("/submit")
@api_errors
def submit():
    """Score the answers and send one attempt event."""
    return submit_response("reading")


@bp.cli.command("resend-events")
def resend_events() -> None:
    """Send Reading and Listening events the planner has not accepted yet."""
    click.echo(f"{send_pending()} event(s) still waiting")
