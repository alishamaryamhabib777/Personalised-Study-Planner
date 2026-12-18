# backend/ — Flask API

The skeleton, Reading, Listening, Speaking and the planner are up; Writing is still a stub. Module ownership is in `../agents/README.md`.

## Structure

```
backend/
  app/
    __init__.py           # create_app() factory + /api/health
    config.py             # env-based config (dev / test / prod) via FLASK_CONFIG
    extensions.py         # db, migrate, jwt; db shares the metadata of models.Base
    identity.py           # current_user_id(): who is calling, browser or module
    schemas.py            # AttemptEvent, shared by M1-M3
    llm.py                # get_chat_model(), the shared LangChain model
    models/
      core.py             # Tahreem: users, plans, attempts, mastery
      content.py          # content_items, shared by M1-M3
    modules/
      __init__.py         # registers every module that has a routes.py
      auth/               # Syed: register / login / refresh / me
      reading/            # Syed: passage generator, sample set
      listening/          # Syed: script generator, text-to-speech, sample sets
      reading_listening/  # Syed: scoring, bands, validator agent, sessions, events
      writing/            # Alisha: generate + submit stubs (501)
      speaking/           # Bisma: exam simulator, speech analysis, band predictor
      planner/            # Tahreem: onboarding, learner model, planner agents
  migrations/             # Flask-Migrate (excluded from ruff)
  tests/                  # pytest; fixtures are described below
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

## Reading and Listening API

`{skill}` is `reading` or `listening`. Every endpoint needs a login token, or `user_id` when another module calls it in-process.

| Endpoint | Purpose |
|---|---|
| `POST /api/{skill}/generate` | Make a set. All settings are optional: `sub_skill` or `question_types`, `question_count` (up to 20), `difficulty`, `topic`, `module_type`, `timed`, `planned_task_id`, and `section` for Listening. Replies 201 with `content_id`, `session_id` and the questions, never the answers. |
| `GET /api/{skill}/content/<content_id>` | Open a set made earlier, e.g. overnight |
| `GET /api/listening/audio/<content_id>` | The recording (WAV) |
| `POST /api/{skill}/submit` | `content_id`, `session_id`, `answers` and `time_sec` by question id, `duration_sec`. Scores, sends one attempt event, and returns the result with evidence sentences. |

- Retry `/submit` with the same `session_id`: it returns the saved result. A set can be submitted once.
- If the planner is down, the event is kept and sent with the student's next submission, or by `flask --app run.py reading resend-events`.
- With no `LLM_PROVIDER`, `/generate` serves the bundled sample sets (`"source": "sample"`). With no `TTS_PROVIDER`, the browser reads the Listening script aloud.
- Band tables and accepted spellings are in `app/modules/reading_listening/config/`.

## Conventions

- One **blueprint per module** in `<module>/routes.py`, registered in `app/modules/__init__.py`. Modules never import each other's internals; they integrate via `docs/integration-contract.md`
- Get the student with `current_user_id()` from `app.identity`, never from the request body
- Call another module with `current_app.test_client()` and put `user_id` in the body
- New tables inherit from `app.models.Base`. Import the model in your module's code, then `flask db migrate -m "..."` + `flask db upgrade`
- In tests, `client` acts as another module and `browser` as a student's browser, which needs `auth_headers`
- Type hints everywhere; `ruff check .` + `ruff format --check .` and `pytest` must pass before you report done
- Dev DB is SQLite (`instance/dev.db`); prod uses `DATABASE_URL` (Cloud SQL Postgres)
