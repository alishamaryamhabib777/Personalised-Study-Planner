# Agent briefs — pick yours

Each file is the working brief for that member's agent. It contains the module spec, owned endpoints/tables, shared duty, MVP scope, and a start-here checklist.

| File | Member | Module + shared duty |
|---|---|---|
| `syed.md` | Syed Ahmed Mujtaba | **M1** Reading & Listening · auth, user accounts, Flask skeleton |
| `alisha.md` | Alisha Maryum Habib | **M2** Writing · GCP deployment + CI |
| `bisma.md` | Bisma Adil | **M3** Speaking · shared UI component library & page layout |
| `tahreem.md` | Tahreem Zafar | **M4** Study Planner & Diagnostics · DB schema, event format, API contracts |

## File-level ownership boundaries

| Path | Owner |
|---|---|
| `backend/app/` skeleton, `config.py`, auth blueprint, `users` | Syed |
| `backend/app/modules/reading*`, `listening*` | Syed |
| `backend/app/modules/writing*` | Alisha |
| `backend/app/modules/speaking*` | Bisma |
| `backend/app/modules/planner*`, `mastery`, `study_plan`, `plan_tasks`, `sub_skills`, core schema | Tahreem |
| `frontend/` shared component library & layout | Bisma |
| `frontend/` per-module pages | each module's owner |
| CI/CD, deploy config | Alisha |
| `docs/integration-contract.md` | Tahreem (frozen after week-2 sign-off) |

Before starting: read `../AGENTS.md` (rules + commands), then your own file, then `../docs/integration-contract.md`.
