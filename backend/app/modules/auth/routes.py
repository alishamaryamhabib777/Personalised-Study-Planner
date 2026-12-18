"""Auth endpoints — register, login, token refresh, current user.

JWT-based (access + refresh) since the Next.js frontend talks to this
API without cookies.
"""

from typing import Any
from uuid import uuid4
from zoneinfo import available_timezones

from flask import jsonify, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt_identity,
    jwt_required,
)
from sqlalchemy import select

from ...extensions import db
from ...models import User
from . import bp
from .models import UserCredential


def _json() -> dict[str, Any]:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _text(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    return value if isinstance(value, str) else ""


def _user_json(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "timezone": user.timezone,
    }


def _tokens(user: User) -> dict[str, Any]:
    return {
        "access_token": create_access_token(identity=user.id),
        "refresh_token": create_refresh_token(identity=user.id),
        "user": _user_json(user),
    }


@bp.post("/register")
def register():
    """Body: email, name, password (8+ chars), timezone (optional, e.g. Asia/Karachi)."""
    data = _json()
    email = _text(data, "email").strip().lower()
    name = _text(data, "name").strip()
    password = _text(data, "password")
    timezone = _text(data, "timezone").strip() or "UTC"

    if "@" not in email or not name or len(password) < 8:
        return jsonify({"error": "email, name and a password of 8+ chars are required"}), 400
    if len(email) > 255 or len(name) > 120:
        return jsonify({"error": "email or name is too long"}), 400
    if timezone not in available_timezones():
        return jsonify({"error": "unknown timezone"}), 400
    if db.session.scalar(select(User).filter_by(email=email)):
        return jsonify({"error": "email already registered"}), 409

    user = User(id=f"u_{uuid4().hex}", email=email, name=name, timezone=timezone)
    db.session.add(user)
    db.session.flush()
    credential = UserCredential(user_id=user.id)
    credential.set_password(password)
    db.session.add(credential)
    db.session.commit()
    return jsonify(_tokens(user)), 201


@bp.post("/login")
def login():
    data = _json()
    email = _text(data, "email").strip().lower()
    user = db.session.scalar(select(User).filter_by(email=email))
    credential = db.session.get(UserCredential, user.id) if user else None
    if credential is None or not credential.check_password(_text(data, "password")):
        return jsonify({"error": "invalid email or password"}), 401
    return jsonify(_tokens(user))


@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    return jsonify({"access_token": create_access_token(identity=get_jwt_identity())})


@bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(User, get_jwt_identity())
    if user is None:
        return jsonify({"error": "user not found"}), 404
    return jsonify({"user": _user_json(user)})
