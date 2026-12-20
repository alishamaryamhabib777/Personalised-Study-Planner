import os

from flask import Blueprint, Response, jsonify

from app.identity import current_user_id
from app.usage import ALLOWANCES, resets_on, used

bp = Blueprint("usage", __name__, url_prefix="/api/usage")
_PROVIDER = {"tts": "TTS_PROVIDER", "stt": "SPEAKING_STT_PROVIDER"}


@bp.get("")
def usage() -> Response:
    """This month's use of each service, for the whole app."""
    current_user_id()  # any logged-in student
    return jsonify(
        resets_on=resets_on().isoformat(),
        services={
            name: {
                "enabled": os.getenv(_PROVIDER[name], "").strip().lower() == "google",
                "used": used(name),
                "limit": allowance.limit,
                "free": allowance.free,
            }
            for name, allowance in ALLOWANCES.items()
        },
    )
