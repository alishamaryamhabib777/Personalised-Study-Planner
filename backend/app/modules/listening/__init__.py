from flask import Blueprint

bp = Blueprint("listening", __name__, url_prefix="/api/listening")

from . import routes  # noqa: E402, F401
