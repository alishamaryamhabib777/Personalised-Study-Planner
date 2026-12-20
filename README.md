# Personalised Study Planner — AI IELTS Preparation

Software Engineering course project (team of four): a complete AI IELTS preparation track for Fenzo — Reading, Listening, Writing, Speaking — tied together by a multi-agent **adaptive study planner**.

**Stack:** Next.js + TypeScript · Flask REST APIs · LangChain/LangGraph · GCP (Cloud Run, Cloud SQL, Cloud Storage)

## Read me first

| Doc | What it is |
|---|---|
| [Module plan PDF](./AI%20IELTS%20Preparation%20with%20Adaptive%20Study%20Planner%20—%20Module%20Plan%20for%20a%20Team%20of%20Fou.pdf) | Original plan — the spec of record |
| [AGENTS.md](./AGENTS.md) | Master guide for AI agents: commands, rules, conventions |
| [agents/](./agents/) | Per-member agent briefs (syed / alisha / bisma / tahreem) |
| [docs/integration-contract.md](./docs/integration-contract.md) | The attempt-event format, endpoints, tables — the contract between modules |
| [docs/roadmap.md](./docs/roadmap.md) | 14-week phases, week-10 gate, MVP vs stretch |
| [docs/deployment.md](./docs/deployment.md) | CI checks and Cloud Run / Cloud SQL deployment setup |

## Team

| Member | Module | Shared duty |
|---|---|---|
| Syed Ahmed Mujtaba | M1 Reading & Listening | Auth, user accounts, Flask skeleton |
| Alisha Maryum Habib | M2 Writing | GCP deployment + CI |
| Bisma Adil | M3 Speaking | Shared UI component library |
| Tahreem Zafar | M4 Study Planner & Diagnostics | DB schema, event format, API contracts |

## Status

Login, Reading, Listening, Speaking, Writing and the planner dashboard are implemented. Writing includes Task 1 charts, Task 2 prompt generation, rubric scoring and feedback. CI runs on GitHub Actions; Cloud Run deployment is enabled after the repository's GCP configuration is added. Setup: `backend/README.md` and `frontend/README.md`. Latest changes for every member: [docs/updates/](./docs/updates/).
