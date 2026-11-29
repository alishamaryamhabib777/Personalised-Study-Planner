# AGENTS.md — AI IELTS Preparation with Adaptive Study Planner

> **Read this first.** Then read your personal brief in `agents/<your-name>.md` before writing any code.

A Software Engineering course project (team of four, 14-week semester): a complete AI IELTS preparation track for **Fenzo** — Reading, Listening, Writing, Speaking — tied together by a multi-agent adaptive study planner.

**Source of truth:** `AI IELTS Preparation with Adaptive Study Planner — Module Plan for a Team of Fou.pdf` in the repo root.

## The loop

```
attempt in any skill → band + sub-skill update → weakness diagnosis
→ plan re-balance → targeted content generated overnight → student studies → new attempt
```

## Stack

| Layer | Tech |
|---|---|
| Frontend | Next.js + TypeScript |
| Backend | Flask REST APIs (Python) |
| Agents | LangChain + LangGraph |
| Infra | GCP — Cloud Run, Cloud SQL (Postgres), Cloud Storage |

## Repo layout

```
AGENTS.md                    ← this file (master agent guide)
agents/                      ← per-member agent briefs — read yours first
docs/                        ← integration contract, roadmap
backend/                     ← Flask app (one blueprint per module)
frontend/                    ← Next.js app (pages per module + shared UI lib)
```

## Module ownership (authoritative — from the plan PDF)

| Member | Module | Shared duty (v1 plan) |
|---|---|---|
| **Syed Ahmed Mujtaba** | M1 Reading & Listening | Auth, user accounts, Flask project skeleton |
| **Alisha Maryum Habib** | M2 Writing | GCP deployment (Cloud Run/SQL/Storage) + CI |
| **Bisma Adil** | M3 Speaking | Shared UI component library & page layout |
| **Tahreem Zafar** | M4 Study Planner & Diagnostics (core) | Database schema, attempt-event format, API contracts |

**Critical path:** Reading is the first skill wired into the planner (its scoring is exact). The week-10 gate requires one full loop: attempt → mastery update → re-planned tasks.

## Commands

### Backend (Flask) — once `backend/` skeleton lands

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows (this team is on Windows)
pip install -r requirements.txt
cp .env.example .env            # then fill in values

flask --app app run --debug     # dev server → http://localhost:5000
flask db migrate                # create migration after model change
flask db upgrade                # apply migrations
pytest                          # all tests
pytest tests/test_reading.py    # one file
ruff check . && ruff format .   # lint + format (must pass before done)
```

### Frontend (Next.js) — once `frontend/` skeleton lands

```bash
cd frontend
npm install
cp .env.example .env.local      # then fill in values

npm run dev                     # dev server → http://localhost:3000
npm run lint                    # must pass before done
npm run format                  # prettier
npm test                        # tests
npm run build                   # production build check
```

## Rules every agent must follow

### 1. Git
- **NEVER commit unless your human teammate explicitly asks.** Prepare changes, report, wait.
- Never commit secrets. `.env`, service-account JSONs, API keys stay local (see `.gitignore`).

### 2. The contract is the API
- Read `docs/integration-contract.md` before touching anything that emits an event or exposes an endpoint.
- The attempt-event format is a **draft until week-2 team sign-off**; after sign-off it is frozen — changes require agreement from all four members. Tahreem leads the contract.
- Every finished practice session emits **exactly one** attempt event to `POST /api/planner/events` before returning success to the student.

### 3. Stay in your lane
- Edit only your module's directories/files plus your shared duty. Shared files (skeleton, UI library, core schema, CI) belong to their owners — propose changes, don't make them.
- Ownership map is above; file-level boundaries are in `agents/README.md`.

### 4. Mock, never block
- Cross-module dependencies are mocked per the contract doc's rule. M4 tests the planner on fake attempt events; M1–M3 test `/generate` and `/submit` by hand. If you're waiting on a teammate's interface, build a stub and move on.

### 5. Conventions
- **Python:** type hints everywhere, `ruff` for lint+format, `pytest` for tests. One Flask blueprint per module under `backend/app/modules/`.
- **TypeScript:** strict mode, ESLint + Prettier. Shared components come from Bisma's UI library — don't fork them.
- **Domain:** band scores are `0–9` in `0.5` steps; `difficulty` and `mastery` are `0–1` floats; sub-skill IDs are `skill.type` lowercase (e.g. `reading.tfng`, `writing.cc`, `speaking.fluency`).
- **Band conversion:** the raw→band table lives in a **config file**, never hardcoded.
- Keep it simple: course project, not production SaaS. Prefer boring, testable code.

### 6. Done means verified
- Run the lint + test commands for whatever you changed before reporting done. If you can't run something, say so — don't claim it works.

## Where things live

- Integration contract, event JSON, endpoints, core tables → `docs/integration-contract.md`
- Semester phases, week-10 gate, MVP vs stretch → `docs/roadmap.md`
- Your module spec + first tasks → `agents/<your-name>.md`
