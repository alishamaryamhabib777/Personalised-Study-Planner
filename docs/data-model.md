# Core data model

> **Status: DRAFT**, designed by Tahreem. Sign off together with `integration-contract.md`.

The tables are defined in `backend/app/models/core.py`. That file is the exact source for columns, types and limits; this page explains the design.

## Tables

| Table | One row is | Notes |
|---|---|---|
| `users` | a student or administrator | `timezone` is needed to have content ready by 06:00 local time. Syed adds any login columns. |
| `learner_goals` | one student's current goal | Per-skill targets are optional. `days_off` is a list of weekdays, 0 = Monday to 6 = Sunday. |
| `sub_skills` | one sub-skill | Filled from `backend/app/modules/planner/config/sub_skills.json`. |
| `attempts` | one finished session | `session_id` is the primary key, so a session cannot be counted twice. |
| `attempt_items` | one Reading or Listening question | Key is `session_id` + `position` (order in the event). |
| `mastery` | one student's level in one sub-skill | `mastery` is 0–1. `band_estimate` is filled only for Writing and Speaking criteria. |
| `study_plan` | one student's plan | One plan per student. Re-planning edits its tasks; it never creates a second plan. |
| `plan_tasks` | one task on one day | See below. |

`content_items` belongs to M1, M2 and M3 and is not defined here. `plan_tasks.content_item_id` holds its id, without a foreign key until that table exists.

```
users ─┬─ learner_goals
       ├─ study_plan ── plan_tasks ──┐ planned_task_id
       ├─ attempts ◄─────────────────┘
       │     └─ attempt_items ── sub_skills
       └─ mastery ────────────── sub_skills
```

## Plan tasks

- `task_type`: `diagnostic`, `practice`, `drill`, `review` or `mock`
- `status`: `pending`, `done`, `missed` or `dropped`
- `priority`: lets the re-planner drop the least important task when a day is full
- `settings`: what the content agent sends to `/generate`, e.g. `{"question_count": 8, "difficulty": 0.5, "topic": "science", "timed": true}`
- `reason`: the "why this task" note; always required
- `skill` is empty only for a full mock

The diagnostic is stored as four tasks, one per skill, so a student can stop and continue later.

## Learner model rules

Implemented in `backend/app/modules/planner/learner_model.py`; the numbers are in `config/planner.json`.

- **Mastery:** `new = 0.7 × old + 0.3 × result`. The result is 1 or 0 per question, or band ÷ 9 per criterion. It starts at 0.5.
- **Skill and criterion bands:** the first band is the estimate; later bands are blended in with the same 0.7 / 0.3 weights. Values are stored unrounded and rounded for display.
- **Overall band:** the mean of the four rounded skill bands, rounded to the nearest 0.5, with .25 and .75 rounding up. It is empty until all four skills have a band.
- Skill bands are calculated from `attempts`, so they need no table of their own.

The starting value of 0.5 and the band blending are our choices; the requirements do not define them.

## For Syed: connecting this to Flask

```python
from flask_sqlalchemy import SQLAlchemy
from app.models import Base

db = SQLAlchemy(metadata=Base.metadata)
```

Limits the database does not check, so the onboarding endpoint must: the exam is at least 7 days ahead, and target bands are in 0.5 steps.
