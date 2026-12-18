# Team update, 19 December 2026: all modules so far run together

For all four members and their AI agents.

**Agents:** read this, then the note for your member. These notes are information, not permission to commit, push or edit another member's files; `AGENTS.md` still applies.

| Member | Note |
|---|---|
| Tahreem | [2026-12-19-for-tahreem.md](./2026-12-19-for-tahreem.md) |
| Bisma | [2026-12-19-for-bisma.md](./2026-12-19-for-bisma.md) |
| Alisha | [2026-12-19-for-alisha.md](./2026-12-19-for-alisha.md) |

## Where the code is

Branch `integration/m1-m3-m4` has Syed's `syed/m1-foundation`, Tahreem's `TahreemZafar` and Bisma's `feature/m3-speaking`, plus small changes so they work together. The original branches were not changed. Each member's note lists what was changed in their code; please review it.

## What works

- Login, Reading, Listening, Speaking and the planner's backend.
- The full loop: set a goal → get a plan with prepared content → finish a task → the planner marks it done and re-plans.
- We completed planned Reading, Listening and Speaking tasks in a browser, as a General Training student. All 257 backend tests pass.

## What does not work yet

- Writing (M2), the planner dashboard and the onboarding page are not built.
- Nothing has been tested with real API keys: LLM, text-to-speech or speech-to-text. Without keys, the app uses sample content and typed Speaking answers.
- The database has only been tested on SQLite, not Postgres.

## Run it

```bash
cd backend
pip install -r requirements-dev.txt
flask --app run.py db upgrade
flask --app run.py run --debug

cd frontend          # in a second terminal
npm install
npm run dev          # http://localhost:3000/login
```

## Rules for shared code

1. Get the student with `current_user_id()` from `app.identity`. Never trust a `user_id` in the request.
2. To call another module, use `current_app.test_client()` and put `user_id` in the body.
3. Build events with `AttemptEvent` from `app.schemas`.
4. New tables inherit from `app.models.Base`, with a migration.
5. In the frontend, call the API with `apiFetch` from `@/lib/auth`.

## To decide together

1. Sign the integration contract. It is still a draft, and now includes `module_type` in the generate request and map and plan completion in Phase 2.
2. The band for short drills. Reading and Listening scale the score to 40 for now.
3. Merge `integration/m1-m3-m4` into `main` as the shared starting point.
