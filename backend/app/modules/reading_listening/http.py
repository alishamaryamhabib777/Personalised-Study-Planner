"""Request handling shared by the two blueprints."""

import json
from collections.abc import Callable
from functools import wraps
from typing import Any

from flask import Response, jsonify, request
from pydantic import BaseModel, ValidationError

from app.identity import current_user_id

from .chain import GenerationError
from .schemas import GenerateSettings, SubmitRequest
from .sessions import (
    Content,
    RequestError,
    content_json,
    load_content,
    require_user,
    save_content,
    submit,
)


def _parse[M: BaseModel](model: type[M]) -> M:
    return model.model_validate(request.get_json(silent=True) or {})


def api_errors(view: Callable[..., Any]) -> Callable[..., Any]:
    """Turn our exceptions into JSON error responses."""

    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        try:
            return view(*args, **kwargs)
        except ValidationError as error:
            details = json.loads(
                error.json(include_url=False, include_context=False, include_input=False)
            )
            return jsonify(error="invalid request", details=details), 400
        except RequestError as error:
            return jsonify(error=error.message), error.status
        except GenerationError as error:
            return jsonify(error=f"could not generate content: {error}"), 502

    return wrapped


def generate_response(
    skill: str, build: Callable[[GenerateSettings], Content]
) -> tuple[Response, int]:
    user_id = current_user_id()
    settings = _parse(GenerateSettings)
    require_user(user_id)
    item = save_content(skill, user_id, settings, build(settings))
    return jsonify(content_json(item)), 201


def content_response(skill: str, content_id: str) -> Response:
    return jsonify(content_json(load_content(skill, current_user_id(), content_id)))


def submit_response(skill: str) -> Response:
    user_id = current_user_id()
    return jsonify(submit(skill, user_id, _parse(SubmitRequest)))
