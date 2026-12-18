"""Who is calling? Use current_user_id() in every endpoint that needs a student.

Two kinds of caller:
- a browser, which sends `Authorization: Bearer <access token>`
- another module in this app (e.g. the planner's overnight run), which uses
  `app.test_client()` and puts `user_id` in the JSON body or query string
"""

from typing import Any

from flask import abort, jsonify, make_response, request
from flask.testing import FlaskClient
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

# Not an HTTP_* key, so no request header can set it from outside.
_INTERNAL = "ielts.internal"


class InternalClient(FlaskClient):
    """The client modules get from app.test_client()."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.environ_base[_INTERNAL] = True


def _claimed_user_id() -> str | None:
    body = request.get_json(silent=True)
    claimed = body.get("user_id") if isinstance(body, dict) else None
    claimed = claimed or request.args.get("user_id")
    return claimed if isinstance(claimed, str) else None


def _fail(status: int, message: str) -> None:
    abort(make_response(jsonify({"error": message}), status))


def current_user_id() -> str:
    """The student's id. Answers 401 without a login and 403 if the request
    names a different student than the one logged in."""
    claimed = _claimed_user_id()
    if request.environ.get(_INTERNAL) and "Authorization" not in request.headers:
        if claimed is None:
            _fail(400, "internal calls must include user_id")
        return claimed
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    if claimed is not None and claimed != user_id:
        _fail(403, "user_id does not match the logged-in user")
    return user_id
