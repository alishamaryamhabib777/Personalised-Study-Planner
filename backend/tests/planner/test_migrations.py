"""The migrations must give the same database as the models."""

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from flask_migrate import upgrade
from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import Base, SubSkill
from app.modules.planner.taxonomy import SUB_SKILLS


def test_migrations_match_models_and_fill_sub_skills(tmp_path, monkeypatch):
    uri = f"sqlite:///{tmp_path / 'migrated.db'}"
    monkeypatch.setattr("app.config.TestConfig.SQLALCHEMY_DATABASE_URI", uri)
    with create_app("test").app_context():
        upgrade()
        with db.engine.connect() as connection:
            context = MigrationContext.configure(connection)
            assert compare_metadata(context, Base.metadata) == []
        saved = {s.id: s.weight for s in db.session.scalars(select(SubSkill))}
        assert saved == {s.id: s.weight for s in SUB_SKILLS.values()}
        db.session.remove()
        db.engine.dispose()
