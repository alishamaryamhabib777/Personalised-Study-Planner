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
| `mastery` | one student's level in one sub-skill | Updated after every attempt. `mastery` is 0–1. `band_estimate` is filled only for Writing and Speaking criteria. |
| `study_plan` | one student's plan | One plan per student. Re-planning edits its tasks; it never creates a second plan. `last_nightly_on` makes sure the overnight run happens once a day. |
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
- `moved_from`: the original date, if the task was missed and moved to a later day

The starting test is stored as four `diagnostic` tasks, one per skill, with no `sub_skill_id` because each one mixes question types. They take about 40 minutes and are spread over several days if the daily limit is short. A student can stop and continue later: unfinished parts move to the next day like any missed task.

## Learner model rules

Implemented in `backend/app/modules/planner/learner_model.py`; the numbers are in `config/planner.json`.

- **Mastery:** `new = 0.7 × old + 0.3 × result`. The result is 1 or 0 per question, or band ÷ 9 per criterion. It starts at 0.5.
- **Skill and criterion bands:** the first band is the estimate; later bands are blended in with the same 0.7 / 0.3 weights. Values are stored unrounded and rounded for display.
- **Overall band:** the mean of the four rounded skill bands, rounded to the nearest 0.5, with .25 and .75 rounding up. It is empty until all four skills have a band.
- Skill bands are calculated from `attempts`, so they need no table of their own.

The starting value of 0.5 and the band blending are our choices; the requirements do not define them.

## Planning rules

Implemented in `diagnosis.py`, `planner.py` and `replanner.py` in `backend/app/modules/planner/`. The numbers are in `config/planner.json`.

**Diagnosis:** priority = gap to target × weight × (1 − mastery). The likely cause comes from the last 3 sessions of the skill, using the first rule that matches:

| Cause | Reading and Listening | Writing and Speaking |
|---|---|---|
| `time_pressure` | Average time is over 1.2 × exam pace (90 s Reading, 45 s Listening) | Not detected: the event has no timing per task |
| `language_level` | Under 50% correct in every question type tried (at least two) | `lr`, `gra`, `pr` |
| `careless_error` | At least 60% correct, and half or more of the mistakes are on easy questions | Not detected |
| `question_type_gap` | Any other mistakes | `tr`, `cc`, `fc` |

**Planner:** each study day gets at most one 10-minute review, then practice up to the daily limit. The highest priority goes first, but sub-skills practised in the last 7 days count for less, so the others get a turn. The final 7 days use 70% of the limit and add no new Reading or Listening question types.

**Re-planner:**

| Event | What changes |
|---|---|
| Attempt scored | Days from tomorrow are refilled. Drills and moved tasks stay where they are. |
| Top weakness is unchanged and its mastery fell | A 15-minute drill is added on the next study day |
| Skill reaches its target | Only light reviews remain, at most one every 3 study days |
| Task missed | It moves to the next day with room. If no day has room, less important tasks are dropped to fit it. If it is the least important, it is not moved. |
| Cause is time pressure | The next practice in that skill is timed |
| Goal changed | Every day from tomorrow is planned again |

## Score predictor

`backend/app/modules/planner/predictor.py` (FR-30) estimates the chance of reaching the overall target by the exam date. It is shown on the dashboard and returned by `GET /api/progress` as `prediction`.

- **Starting point:** each skill's current estimate from the learner model.
- **Rate of improvement:** the trend of the student's own attempts, once there are at least 3 attempts over at least 14 days. With fewer, it assumes 0.05 bands a week. The student's trend is always pulled towards that default, more strongly when there are few attempts, and capped at +0.125 (half a band a month) or −0.1 bands a week, and ±1 band in total.
- **Uncertainty:** 0.5 band for practice estimates, plus more for each week until the exam.
- **Overall chance:** 4,000 simulated exam days, rounding each skill and the overall band with the IELTS rules. Skills share half of their luck, because a good or bad day tends to affect all four.
- **Shown rounded to 5%**, between "under 5%" and "over 95%", so it does not look more exact than it is.
- There is no prediction until every skill has at least one attempt.

All the numbers are in `config/planner.json` under `prediction`. **They are assumptions, not measurements.** In the pilot, save each student's predicted chance and compare it with their final bands, then adjust the numbers.

## Agent workflow

`backend/app/modules/planner/graph.py` (LangGraph):

```
supervisor ─ repeated attempt ──────────────────────────────► end
     │
diagnostic agent ─┬─ new student ─► planner ──────┐
                  ├─ goal changed ─► re-planner ──┼───────────► end
                  └─ attempt or overnight run ─► move missed tasks
                                    │                │
                      attempt ─► re-planner ─► end   │ overnight
                                                     ▼
                         note writer (LLM) ─► content agent ─► end
```

- An attempt only re-plans, so the student's next plan is ready within seconds. Content is generated overnight.
- `flask planner nightly` runs the overnight step. Run it every hour: each student is handled once, between 02:00 and 06:00 in their own time zone. `--user u_1042` runs one student at once.
- The LLM only rewords the "why this task" notes for today's tasks. With no LLM configured, or if it fails, the planner's own notes are kept. The prompt is `config/prompts/why_this_task.md`.

## For Syed: connecting this to Flask

```python
from flask_sqlalchemy import SQLAlchemy
from app.models import Base
from app.modules.planner.routes import init_planner, planner_bp

db = SQLAlchemy(metadata=Base.metadata)

def create_app():
    ...
    db.init_app(app)
    app.register_blueprint(planner_bp)  # adds /api itself; no url_prefix needed
    init_planner(app)  # optional: init_planner(app, llm=<LangChain chat model>)
```

Packages the planner needs in `requirements.txt`: `flask`, `flask-sqlalchemy`, `sqlalchemy`, `pydantic`, `langgraph`, `langchain-core`, `tzdata` (time zones on Windows), and `pytest`, `ruff` for development.

The endpoints use the logged-in student (`current_user_id()` in `app/identity.py`), so students can see only their own data. Other modules in the app name the student with `user_id`.

Limits the database does not check, so the onboarding endpoint must: the exam is at least 7 days ahead, and target bands are in 0.5 steps.
