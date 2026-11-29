# backend/ — Flask API

The skeleton is up: app factory, env config, JWT auth, one blueprint per module, migrations, pytest + ruff. Module owners fill in their `501` stubs — see `../agents/README.md` for ownership.

## Structure

```
backend/
  app/
    __init__.py           # create_app() factory + /api/health
    config.py             # env-based config (dev / test / prod) via FLASK_CONFIG
    extensions.py         # db, migrate, jwt — bound in the factory
    models/
      user.py             # users table (import new models in models/__init__.py)
    modules/
      auth/               # Syed — register / login / refresh / me  (WORKING)
      reading/            # Syed — M1: generate + submit stubs
      listening/          # Syed — M1: generate + submit stubs
      writing/            # Alisha — M2: generate + submit stubs
      speaking/           # Bisma — M3: generate + submit stubs
      planner/            # Tahreem — M4: onboarding/events/today/progress stubs
  migrations/             # Flask-Migrate (excluded from ruff)
  tests/                  # pytest — conftest provides app/client/auth_headers
  run.py                  # flask --app run.py ...
  requirements.txt        # runtime deps
  requirements-dev.txt    # + pytest, ruff
  .env.example            # copy to .env, never commit .env
```

## First run

```bash
py -m venv .venv && .venv/Scripts/activate   # or: .venv\Scripts\python -m pip install -r requirements-dev.txt
pip install -r requirements-dev.txt
cp .env.example .env
flask --app run.py db upgrade              # creates instance/dev.db
flask --app run.py run --debug             # → http://localhost:5000
```

`GET /api/health` should return `{"status": "ok"}`. Auth works end-to-end:
`POST /api/auth/register` → `POST /api/auth/login` → `GET /api/auth/me` with `Authorization: Bearer <token>`.

## Conventions

- One **blueprint per module**, registered in `app/modules/__init__.py` — modules never import each other's internals; integration is via `docs/integration-contract.md`
- Protected endpoints use `@jwt_required()`; the current user is `get_jwt_identity()` → `User` id
- Add models under `app/models/`, import them in `models/__init__.py`, then `flask db migrate -m "..."` + `flask db upgrade`
- Type hints everywhere; `ruff check .` + `ruff format --check .` and `pytest` must pass before you report done
- Dev DB is SQLite (`instance/dev.db`); prod uses `DATABASE_URL` (Cloud SQL Postgres)
