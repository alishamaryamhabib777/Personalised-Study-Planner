from flask import Blueprint

bp = Blueprint("speaking", __name__, url_prefix="/api/speaking")

from . import routes  # noqa: E402, F401
