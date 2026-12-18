# For Tahreem (M4): changes to your code, 19 December 2026

Syed merged your branch `TahreemZafar` (at `c7d02b8`) with login, Reading, Listening and Speaking on branch `integration/m1-m3-m4`, and made the changes below there. Your own branch was not touched. All your tests pass.

Please review the changes. If you agree, continue from `integration/m1-m3-m4` so you do not have to repeat the merge.

## What was changed

| Change | Files | Why |
|---|---|---|
| Onboarding, events, today and progress need a login | `planner/routes.py` | Anyone could read or change another student's plan by sending their `user_id`. Calls from other modules still work. |
| `listening.map_plan_completion` is reserved for Phase 2; the other three Listening types weigh 1/3 each | `config/sub_skills.json` | It belongs to Section 2, outside the MVP. With no content for it, it would be scheduled again and again. |
| The generate request includes `module_type`, taken from the goal | `content.py`, `graph.py`, `diagnosis.py`, `store.py` | General Training students were getting Academic content. |
| Only `content_id` is accepted from `/generate` | `content.py` | Speaking now sends it. |
| New migration for your tables, which also fills `sub_skills` | `migrations/versions/e0f4a5b6c7d8_planner_core_tables.py` | There was none. |
| `test_one_row_in_every_table` checks only the core tables | `tests/planner/test_models.py` | Other modules add tables to the same `Base`. |
| New tests for login, `module_type` and migrations | `tests/planner/` | |
| Formatted to 100-character lines | `planner/`, `tests/planner/` | Project style |

`docs/integration-contract.md` and `docs/data-model.md` were updated to match. Both are still drafts, and the contract is yours to approve.

## How to use it

- Get the student with `current_user_id()` from `app.identity`.
- From the dashboard, start a task with `/reading?content=<content_id>&task=<task id>`. `/listening` and `/speaking` work the same way. If a task has no content, link to the page without `content`.
- In dashboard pages, call the API with `apiFetch` from `@/lib/auth`.
- If you change `sub_skills.json`, add a migration for the table too.

## Still open

- The `mastery` table is never written. Progress is calculated from the saved attempts, so either fill the table or remove it.
- The dashboard and onboarding pages. The navigation already links to `/dashboard`.
- Syed's view on your sign-off questions: the planner saves attempts (1); short drills are scaled to 40 and always send a band (2); mastery per session looks fairer (3); the Listening IDs are right without map and plan completion (5).
