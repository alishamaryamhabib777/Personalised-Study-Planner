# For Alisha (M2 and deployment): changes from M1, 19 December 2026

There is no Writing branch on GitHub yet, so nothing overlaps. Start from branch `integration/m1-m3-m4`, which has login, Reading, Listening, Speaking and the planner working together.

## Writing module

- `backend/app/modules/writing/routes.py` has stubs for `/generate` and `/submit`. If you already have your own files there, keep yours; the file only needs a blueprint called `bp`.
- Shared code to use:

| Need | Use |
|---|---|
| The logged-in student | `current_user_id()` from `app.identity` |
| An LLM | `get_chat_model()` from `app.llm`; it returns `None` when none is configured |
| Saving prompts and chart data | `ContentItem` from `app.models.content`; put nothing in `payload` that the student should not see |
| The attempt event | `AttemptEvent` from `app.schemas`, with `criteria` `tr`, `cc`, `lr`, `gra` and `items=[]` |
| Sending the event | `current_app.test_client().post("/api/planner/events", json=event.model_dump(mode="json"))` |
| Login in the frontend | `apiFetch` from `@/lib/auth` |

- The planner's request and the event rules are in `docs/integration-contract.md`, which is still a draft. `/generate` must return `content_id`, and `GET /api/writing/content/<content_id>` should open it. Until Writing is built, planned Writing tasks stay without content.
- `speaking/routes.py` is a short example of saving content and sending the event.

## Deployment and CI

- CI for the backend, from `backend/`: `pip install -r requirements-dev.txt`, `ruff check .`, `ruff format --check .`, `pytest`. No keys are needed.
- CI for the frontend, from `frontend/`: `npm ci`, `npm run typecheck`, `npm run build`. Set `API_URL` to the backend address when building.
- Python 3.12. The app is created by `app:create_app()`. Set `FLASK_CONFIG=prod`, and run `flask --app run.py db upgrade` on each deploy.
- Required in production: `SECRET_KEY`, `JWT_SECRET_KEY`, `DATABASE_URL`. The defaults are for development only.
- Optional: `LLM_PROVIDER`, `LLM_MODEL` and its key; `TTS_PROVIDER=google`; `AUDIO_BUCKET`. The packages each one needs are listed in `requirements.txt`.
- Cloud Run needs `AUDIO_BUCKET`, because files on its disk do not last.
- Generating a set makes several LLM calls in one request, so allow a long request timeout.
- Scheduled jobs: `flask planner nightly` every hour (Tahreem's), and `flask reading resend-events` to resend attempt events the planner missed.
- The migrations have only been run on SQLite, not yet on Postgres.
