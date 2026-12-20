# Integration Contract — how the four modules connect

> **Status: DRAFT until week-2 team sign-off** (led by Tahreem; all four members sign).
> After sign-off this file is frozen — changes require agreement from all four members.

The four modules stay independent as long as they agree on one thing: **every finished session produces an attempt event in the same format, sent to the planner.**

## Attempt event

Sent by M1, M2 and M3 to `POST /api/planner/events` after every completed session.

```json
{
    "user_id": "u_1042",
    "session_id": "s_88310",
    "skill": "reading",
    "module_type": "academic",
    "completed_at": "2027-02-10T18:42:00+05:00",
    "duration_sec": 1260,
    "band": 6.5,
    "criteria": null,
    "items": [
        {"sub_skill": "reading.tfng", "correct": false, "time_sec": 95, "difficulty": 0.6},
        {"sub_skill": "reading.matching_headings", "correct": true, "time_sec": 48, "difficulty": 0.5}
    ],
    "error_tags": ["misread_not_given"],
    "planned_task_id": "t_552"
}
```

### Field rules

Every field must be present, and unknown fields are rejected. The checks are implemented in `backend/app/modules/planner/events.py`, with sample events in `backend/tests/planner/fixtures/`.

- `session_id`: unique across all modules. Reuse the same id when retrying.
- `skill`: `reading` | `listening` | `writing` | `speaking`
- `module_type`: `academic` | `general_training`
- `completed_at`: ISO 8601 **with a timezone**
- `band`: `0–9` in `0.5` steps
- `criteria`: for **Reading/Listening** `null`; for **Writing/Speaking** exactly these four bands:
  - Writing: `{"tr": 6.0, "cc": 5.5, "lr": 6.5, "gra": 6.0}` (`tr` covers Task Achievement in Task 1 and Task Response in Task 2)
  - Speaking: `{"fc": 6.0, "lr": 6.5, "gra": 6.5, "pr": 6.5}`
- `items`: for **Reading/Listening** one entry per question, at least one, in the order answered (`sub_skill`, `correct`, `time_sec`, `difficulty` 0–1); for **Writing/Speaking** empty `[]`
- `error_tags`: free-form recurring-error labels, e.g. `articles`, `filler_words`, `misread_not_given`; `[]` if there are none
- `planned_task_id`: set when the session came from the planner's task list; `null` for self-started practice

### Responses from `POST /api/planner/events`

| Case | Status | Effect |
|---|---|---|
| Valid event | `202`, body `{"status": "accepted"}` | Saved, and the plan is updated before the reply |
| `session_id` already received | `202`, body `{"status": "duplicate"}` | Nothing changes, so retrying is safe |
| Invalid event, or unknown `user_id` | `400`, body `{"error": ..., "details": [...]}` | Nothing is saved; the plan is unchanged |

An unknown `planned_task_id` is stored as `null` (self-started practice).

If the planner cannot be reached, the module keeps the event and sends it again.

## Generate request (planner → skill modules)

Every night the planner's content agent calls `POST /api/{skill}/generate` once for each of the day's tasks:

```json
{
    "user_id": "u_1042",
    "planned_task_id": "t_552",
    "module_type": "academic",
    "task_type": "practice",
    "sub_skill": "reading.tfng",
    "topic": "science",
    "minutes": 20,
    "difficulty": 0.6,
    "timed": false,
    "question_count": 13
}
```

- `task_type`: `diagnostic` (starting test, mixed question types, `sub_skill` is `null`), `practice`, `drill` or `review`
- `question_count`: Reading and Listening only
- Modules may ignore fields they do not use, and must accept requests from students without these fields.

The reply must include `"content_id"`: the id the module needs to open this content when the student starts the task. Open it with `GET /api/{skill}/content/<content_id>`. If a module fails 3 times, the task stays without content, and the module should generate content when the student starts it.

## Sub-skills

The official list, with weights, is `backend/app/modules/planner/config/sub_skills.json`. Weights within a skill are equal and add up to 1.

| Skill | IDs in the MVP | Reserved for Phase 2 |
|---|---|---|
| Reading | `reading.mcq`, `reading.tfng`, `reading.matching_headings`, `reading.sentence_completion`, `reading.short_answer` | `reading.ynng`, `reading.matching_information`, `reading.summary_completion`, `reading.diagram_labelling` |
| Listening | `listening.form_completion`, `listening.note_completion`, `listening.table_completion` | `listening.map_plan_completion` |
| Writing | `writing.tr`, `writing.cc`, `writing.lr`, `writing.gra` | |
| Speaking | `speaking.fc`, `speaking.lr`, `speaking.gra`, `speaking.pr` | |

Reserved IDs are rejected until they are added to the file.

## REST endpoints (Flask)

| Endpoint | Owner | Purpose |
|---|---|---|
| `POST /api/onboarding` | M4 | Save goals and start the diagnostic |
| `GET /api/onboarding` | M4 | The student's current goal, to fill in the form when they change it (`404` before onboarding) |
| `POST /api/{skill}/generate` | M1, M2, M3 | Generate content with given settings; called by the student or by the planner's content agent |
| `POST /api/{skill}/submit` | M1, M2, M3 | Score an attempt and emit the attempt event |
| `POST /api/planner/events` | M4 | Receive an attempt event and run the agent graph |
| `GET /api/planner/today` | M4 | Today's tasks with reasons |
| `GET /api/planner/plan?from=&days=` | M4 | The plan day by day for the dashboard calendar (default: 14 days from today, at most 62) |
| `GET /api/progress` | M4 | Band trajectory, criterion breakdown and the chance of reaching the target (`prediction`) for the dashboard |

## Core tables

| Table | Design owner | Key columns |
|---|---|---|
| `users`, `learner_goals` | M4 | module type, target band per skill, exam date, minutes per day |
| `sub_skills` | M4 | id (e.g. `reading.tfng`), skill, name, weight |
| `content_items` | M1, M2, M3 | id, skill, type, payload JSON, answer key, difficulty, sub-skill tags |
| `attempts`, `attempt_items` | M4 (filled from the events M1–M3 send) | the attempt event above |
| `mastery` | M4 | user, sub-skill, mastery 0–1, band estimate, updated_at |
| `study_plan`, `plan_tasks` | M4 | date, task type, settings, status, reason text |

The full design is in [data-model.md](./data-model.md).

## Rule for parallel work

Until a module is ready, the others use a **mock**:

- M4 can test the planner on fake attempt events from day one.
- M1–M3 can test `/generate` and `/submit` by hand before the planner calls them.

If a cross-module interface isn't implemented yet, build a stub — never sit blocked.

## To decide at sign-off

1. **Who saves attempts?** The original plan has M1–M3 writing `attempts` directly. This draft has the planner save them from the event, so there is one writer and duplicates are easy to spot.
2. **What band does a short drill get?** The conversion table needs a score out of 40, but a drill may have 8 questions. `band` is currently required on every event. Should drills scale their score up to 40, or send `null`?
3. **Should mastery update per question or per session?** The current rule updates after every question, so the last few answers dominate. With 4 of 8 correct, starting at 0.5, mastery ends at 0.21 if the correct answers came first and 0.79 if they came last. Using the session's average gives 0.50 either way.
4. **Does the planner need to know Writing Task 1 from Task 2?** Task 2 counts double, but the event does not say which task was done.
5. **Are the Listening IDs right for Sections 1 and 4?** Syed proposes keeping map and plan completion for Phase 2, since it belongs to Section 2. The list above already does this.

## Sign-off

| Member | Module | Agreed (date) |
|---|---|---|
| Syed Ahmed Mujtaba | M1 Reading & Listening | |
| Alisha Maryum Habib | M2 Writing | |
| Bisma Adil | M3 Speaking | |
| Tahreem Zafar | M4 Study Planner | |
