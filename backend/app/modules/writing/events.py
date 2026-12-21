import json
import urllib.request
from typing import Any

from flask import current_app

from app.schemas import AttemptEvent


def emit_attempt_event(event: AttemptEvent) -> dict[str, Any]:
    payload = event.model_dump(mode="json")
    url = current_app.config.get("PLANNER_EVENTS_URL")
    if url:
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return {"status_code": response.status, **json.loads(response.read() or b"{}")}
        except Exception as exc:  # noqa: BLE001 - report transport failure
            return {"status_code": 502, "error": str(exc)}

    response = current_app.test_client().post("/api/planner/events", json=payload)
    return {"status_code": response.status_code, **(response.get_json(silent=True) or {})}
