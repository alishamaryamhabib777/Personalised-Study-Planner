"""Shared Flask extensions — instantiated once, bound in create_app()."""

from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from .models import Base

# The models are plain SQLAlchemy classes on Base (docs/data-model.md), so the
# extension shares their metadata instead of using db.Model.
db = SQLAlchemy(metadata=Base.metadata)
migrate = Migrate()
jwt = JWTManager()
