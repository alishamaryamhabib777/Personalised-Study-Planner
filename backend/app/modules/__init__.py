"""Module blueprints — one per owner. See agents/README.md for the ownership map."""

from flask import Flask


def register_blueprints(app: Flask) -> None:
    from . import auth, listening, planner, reading, speaking, writing

    app.register_blueprint(auth.bp)
    app.register_blueprint(reading.bp)
    app.register_blueprint(listening.bp)
    app.register_blueprint(writing.bp)
    app.register_blueprint(speaking.bp)
    app.register_blueprint(planner.bp)
