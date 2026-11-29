from flask import Blueprint

bp = Blueprint("reading", __name__, url_prefix="/api/reading")

from . import routes  # noqa: E402, F401
