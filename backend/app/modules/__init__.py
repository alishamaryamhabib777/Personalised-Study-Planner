"""Module blueprints — one per owner. See agents/README.md for the ownership map."""

from importlib import import_module
from importlib.util import find_spec

from flask import Flask

# module -> (blueprint name in its routes.py, url prefix, or None to keep its own)
_MODULES: dict[str, tuple[str, str | None]] = {
    "auth": ("bp", None),
    "reading": ("bp", None),
    "listening": ("bp", None),
    "writing": ("bp", None),
    "speaking": ("bp", "/api/speaking"),
    "planner": ("planner_bp", None),
    "usage": ("bp", None),
}


def register_blueprints(app: Flask) -> None:
    """Register every module that has a routes.py. One that has not landed yet is
    skipped, so branches can merge in any order."""
    for name, (attribute, prefix) in _MODULES.items():
        package = f"{__name__}.{name}"
        if find_spec(package) is None or find_spec(f"{package}.routes") is None:
            app.logger.debug("module %s is not here yet", name)
            continue
        options = {"url_prefix": prefix} if prefix else {}
        app.register_blueprint(getattr(import_module(f"{package}.routes"), attribute), **options)
