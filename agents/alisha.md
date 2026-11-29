# Agent brief — Alisha Maryum Habib · M2 Writing

> Your module is the most **self-contained** in the project: prompt in → essay scored → criteria bands out. You can build and demo nearly all of it without waiting on anyone.

## Shared duty: GCP deployment + CI

- Cloud Run service(s) for the Flask API, Cloud SQL (Postgres), Cloud Storage bucket for generated assets (chart images, later audio)
- CI pipeline (e.g. GitHub Actions): lint → test → build → deploy
- Needs the repo + a GCP project/billing account — flag to your human early; the work itself is independent of module code
- Keep everyone's code deployable: document the expected `Dockerfile`/entrypoint convention once the skeleton exists

## Module spec (from the plan)

### 1. Task 1 and Task 2 prompt generator
- **Academic Task 1:** generate synthetic data first, then draw a line graph, bar chart, pie chart, table, process diagram or map with **matplotlib**. Store the underlying data with the image so the scorer knows the true figures and can check whether the essay reports them correctly
- **General Training Task 1:** formal, semi-formal, informal letter prompts
- **Task 2:** essay prompts by type — opinion, discussion, problem & solution, advantages & disadvantages, two-part question

### 2. Rubric-based band scorer
- Four official criteria: Task Achievement/Response (`tr`), Coherence & Cohesion (`cc`), Lexical Resource (`lr`), Grammatical Range & Accuracy (`gra`)
- Prompt carries public band descriptors + anchor essays with known bands for calibration
- **Score each essay 3× and keep the median** (reduces run-to-run variance)
- Flag essays under 150 words (Task 1) / 250 words (Task 2)
- Accuracy check: predicted bands vs a small human-marked set → report mean absolute error

### 3. Feedback and revision tracker
- Sentence-level comments: grammar, word choice, collocations, repetition
- Paragraph-structure check: topic sentence, support, linking
- A rewritten band-8 version for comparison
- On resubmit: diff of what changed + how each criterion moved
- Recurring error categories (`articles`, `subject_verb_agreement`, `informal_register`…) → `error_tags` sent to planner as sub-skill weaknesses

## Your endpoints

`POST /api/writing/generate` · `POST /api/writing/submit`

Events use **`items: []` + `criteria` filled**, e.g. `{"tr": 6.0, "cc": 5.5, "lr": 6.5, "gra": 6.0}` (see `docs/integration-contract.md`).

## MVP vs stretch

- **MVP:** Academic Task 1 (line, bar, pie) + Task 2; four-criterion scorer; sentence-level feedback
- **Stretch:** process diagrams & maps; GT letters; revision diff view

## Start here

1. Task 2 generator + four-criterion scorer (pure LLM chains — no infra needed)
2. Median-of-3 scoring + word-count flags
3. Task 1 synthetic-data → matplotlib chart pipeline
4. Feedback tracker + `error_tags` mapping
5. Writing practice + feedback pages (placeholder components until Bisma's library lands)
6. CI/deploy pipeline once Syed's skeleton exists

**Constraints reminder:** no commits without explicit permission · emit events per `docs/integration-contract.md` · the human-marked calibration set is yours to assemble — keep it small but real
