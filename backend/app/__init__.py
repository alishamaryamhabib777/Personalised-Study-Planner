"""Flask application factory for the IELTS prep platform.

One blueprint per module — see agents/README.md for ownership.
Modules never import each other's internals; they integrate via
docs/integration-contract.md.
"""

from flask import Flask, jsonify

from .config import get_config
from .extensions import db, jwt, migrate
from .identity import InternalClient


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))
    # Modules call each other through app.test_client(); this marks those calls
    # as internal so they need no login token. See identity.py.
    app.test_client_class = InternalClient

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    from .modules import register_blueprints

    register_blueprints(app)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "ielts-prep-api"})

    return app
