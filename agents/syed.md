# Agent brief — Syed Ahmed Mujtaba · M1 Reading & Listening

> You own the **heaviest and most critical-path** slice: a full content module **plus** the platform foundation everyone builds on. Reading is the first skill wired into the planner — the week-10 gate runs through your code.

## Shared duty: Flask skeleton + auth + user accounts

Build first — four people depend on it:

- Flask app factory + blueprint-per-module layout (`backend/app/modules/{reading,listening,writing,speaking,planner}`) so each member drops in their own blueprint without merge fights
- `config.py` with env-based config (dev/test/prod), `.env.example`
- `users` table + auth (registration, login, session/JWT — pick one, document it)
- `requirements.txt`, `pytest` + `ruff` wired up, `flask db` migrations (Flask-Migrate)

## Module spec (from the plan)

### 1. Passage and question generator
- LLM chain writes Academic or General Training passages, **700–900 words**
- Question types: MCQ, True/False/Not Given, Yes/No/Not Given, matching headings, matching information, sentence & summary completion, diagram labelling, short answer
- Output JSON per question: `question`, `type`, `answer_key`, `accepted_variants`, `evidence_sentence`, `difficulty` (0–1), `sub_skill`
- **Validator agent** re-answers each question from the passage alone; rejects anything it can't answer → no ambiguous keys (generator replaces rejected items)

### 2. Listening audio pipeline
- Script generator for the four IELTS sections: everyday conversation, everyday monologue, academic discussion, academic lecture
- Google Cloud TTS, multi-speaker, British / Australian / North American accents
- Player plays the recording **once** (like the real exam), question time before each section
- Form/note/table/map/plan completion questions tied to audio timestamps

### 3. Auto-scoring and band conversion
- Check against answer key + accepted spelling variants + word-limit rules ("NO MORE THAN TWO WORDS")
- Raw /40 → band via a **config-file conversion table** (adjustable, never hardcoded)
- Log per-question-type accuracy and time per question; wrong answers show the evidence sentence highlighted in passage/transcript

## Your endpoints

`POST /api/reading/generate` · `POST /api/reading/submit` · `POST /api/listening/generate` · `POST /api/listening/submit`

`/generate` accepts settings from the planner's content agent (e.g. `"8 TFNG questions, medium difficulty, science topic"`) **and** direct student calls. `/submit` scores and emits one attempt event (`items[]` filled, `criteria: null`).

## What you can build with zero dependencies

Everything above except: the real `POST /api/planner/events` (mock it — Tahreem's), the shared UI components (use placeholders — Bisma's), deployment (Alisha's — just stay containerizable).

## MVP vs stretch

- **MVP:** Academic passages, 5 question types; Listening Sections 1 & 4; auto-scoring + band conversion
- **Stretch:** all question types, GT reading, full timed mock

## Start here

1. `backend/` skeleton: app factory, config, blueprint layout, `users` + auth, pytest/ruff, `.env.example`
2. `content_items` writes for reading/listening
3. Reading generator chain + validator (the intellectual core — hardest part, start early)
4. Scorer + band conversion (pure functions, unit-testable — quick win)
5. Listening pipeline (needs a GCP TTS API key — flag to your human)
6. M1 frontend pages (placeholder components until Bisma's library lands)

**Constraints reminder:** no commits without explicit permission · event format is Tahreem's contract — build to `docs/integration-contract.md`, propose don't decree · sub-skill IDs are yours to propose: `reading.*`, `listening.*`
