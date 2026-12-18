"""Emit the attempt event to the planner (POST /api/planner/events).

Default: call the endpoint in-process through Flask's test client, so no extra services are
needed locally. If PLANNER_EVENTS_URL is set in config, POST to that URL instead.
"""

import json
import urllib.request
from typing import Any

from flask import current_app

from ...schemas import AttemptEvent


def emit_attempt_event(event: AttemptEvent) -> dict[str, Any]:
    payload = event.model_dump(mode="json")
    url = current_app.config.get("PLANNER_EVENTS_URL")
    if url:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return {"status_code": resp.status, **json.loads(resp.read() or b"{}")}
        except Exception as exc:  # noqa: BLE001 - report any transport failure
            return {"status_code": 502, "error": str(exc)}

    resp = current_app.test_client().post("/api/planner/events", json=payload)
    return {"status_code": resp.status_code, **(resp.get_json(silent=True) or {})}
