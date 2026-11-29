# Agent brief — Tahreem Zafar · M4 Study Planner & Diagnostics (core)

> You own the **largest module** — the brain that makes this more than four practice apps — plus leadership of the contract that ties everyone together. Uniquely, you can test your entire module on fake data from day one.

## Shared duty: DB schema + attempt-event format + API contracts

- You **lead the week-2 contract agreement**: convene it, present `docs/integration-contract.md`, collect all four signatures, then freeze it
- Design authority over all core tables — `users`, `learner_goals`, `sub_skills`, `attempts`, `attempt_items`, `mastery`, `study_plan`, `plan_tasks` (Syed implements the skeleton/migrations; you specify what they store)
- Own the official `sub_skills` taxonomy — modules propose IDs like `reading.tfng`, you ratify names + weights

## Module spec (from the plan)

### 1. Learner model and diagnostic test
- Onboarding: Academic or General Training, target overall + per-skill bands, exam date, minutes/day, days off
- 40-minute diagnostic sampling all four skills (uses M1–M3 generators — mock until they exist)
- Learner model: every attempt from every module; mastery 0–1 per sub-skill (recency-weighted); estimated band per skill + overall

### 2. Multi-agent planner graph (LangGraph)
- **Supervisor:** receives session-completed events, routes work
- **Diagnostic agent:** ranks weaknesses — priority = gap to target × skill weight × room to improve; labels likely cause (question-type gap / time pressure / careless error / language level)
- **Planner agent:** lays out remaining days — new practice + spaced review + full mock every 7–10 days; lighter final week
- **Re-planner:** after each session or missed day, rebalances *only remaining days* (never rebuilds the plan)
- **Content agent:** calls M1–M3 `/generate` with settings, e.g. `"Reading, 8 TFNG questions, medium difficulty, science topic"`

### 3. Plan and progress dashboard (Next.js)
- Day-by-day calendar, today's tasks, one-click start
- Band trajectory per skill vs target line; criterion breakdown for Writing/Speaking
- "Why this task" note per item, written by the planner agent
- Stretch: score predictor (likelihood of hitting target by exam date)

## Your endpoints

`POST /api/onboarding` · `POST /api/planner/events` · `GET /api/planner/today` · `GET /api/progress`

You **consume** attempt events (all skills) and **call** `POST /api/{skill}/generate` (all modules) — mock both directions until they're real.

## MVP vs stretch

- **MVP:** onboarding, diagnostic, mastery model, planner + re-planner agents, today view, band trajectory
- **Stretch:** score predictor; reminders; auto-scheduled mocks

## Start here

1. `mastery` model + fake attempt-event ingester — the whole module runs on mock events from day one
2. Core table designs (all of them — you're design authority)
3. Planner + re-planner agents on seeded fake history
4. `GET /api/planner/today` + dashboard today view
5. Content-agent calls → real modules as they come online (Reading first)
6. Diagnostic assembly (needs M1–M3 `/generate`; mock until then)

**Constraints reminder:** no commits without explicit permission · re-planner never touches past days · every plan task carries a `reason` string ("why this task") · you're the only module that *reads* every other's output — keep `docs/integration-contract.md` honest
