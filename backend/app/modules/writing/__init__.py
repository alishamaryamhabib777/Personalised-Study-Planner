from flask import Blueprint

bp = Blueprint("writing", __name__, url_prefix="/api/writing")

from . import routes  # noqa: E402, F401
