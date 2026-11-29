# backend/ — Flask API

> Placeholder. The skeleton is **Syed's** shared duty (auth, app factory, blueprint layout). Do not scaffold here unless that's your brief — see `../agents/README.md` for ownership.

## Planned structure

```
backend/
  app/
    __init__.py           # app factory
    config.py             # env-based config (dev / test / prod)
    modules/
      auth/               # Syed — users, registration, login
      reading/            # Syed — M1
      listening/          # Syed — M1
      writing/            # Alisha — M2
      speaking/           # Bisma — M3
      planner/            # Tahreem — M4
    models/               # SQLAlchemy models (schema design: Tahreem)
  migrations/             # Flask-Migrate
  tests/
  requirements.txt
  .env.example
```

## Conventions

- One **blueprint per module**, registered in the app factory — modules never import each other's internals; they talk via `docs/integration-contract.md`
- Type hints everywhere; `ruff` lint+format; `pytest` tests
- Band conversion tables and LLM prompt configs live in **config files**, not code
- Commands are in `../AGENTS.md` (backend section)
