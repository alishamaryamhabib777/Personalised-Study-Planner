# Semester roadmap and scope

14-week semester. The deciding milestone is **week 10**: by then one skill must run the whole loop from attempt to re-planned tasks. All four members work in parallel in every phase. **Reading is the first skill wired into the planner** — its scoring is exact, which makes the loop easiest to test.

> The phase split below is a working interpretation of the plan's "5 phases, 4 gates" graphic — the only dates fixed by the plan are the week-2 contract agreement and the week-10 loop gate.

| Phase | Weeks | Gate at the end |
|---|---|---|
| 1. Foundations | 1–2 | Attempt-event format agreed; Flask skeleton + auth running; DB schema drafted |
| 2. Generators | 3–5 | Each module's `/generate` returns valid content by hand |
| 3. Scoring | 5–8 | Each module's `/submit` emits a valid attempt event; planner consumes mock events end-to-end |
| 4. The loop | 8–10 | **Gate:** Reading attempt → mastery update → re-planned next day, no manual steps |
| 5. Polish & pilot | 11–14 | All four skills in the loop; deployed on GCP; evaluation report + demo |

## MVP vs stretch

| Module | MVP (must ship) | Stretch (if time permits) |
|---|---|---|
| M1 Reading & Listening | Academic passages with 5 question types; Listening Sections 1 and 4; auto-scoring and band conversion | All question types; General Training reading; full timed Reading and Listening mock |
| M2 Writing | Academic Task 1 (line, bar, pie) and Task 2; four-criterion band scorer; sentence-level feedback | Process diagrams and maps; General Training letters; revision diff view |
| M3 Speaking | Parts 1–3 simulator; fluency metrics from transcript; four-criterion band estimate | Phoneme-level pronunciation scoring; accent-aware feedback |
| M4 Study Planner | Onboarding, diagnostic, mastery model, planner and re-planner agents, today view and band trajectory | Score predictor (chance of reaching target by exam date); reminders; auto-scheduled full mocks |

## Final evaluation

Report the Writing and Speaking band error against human-marked samples, the share of generated questions that pass validation, and — from the pilot — whether students followed the plan and how their band estimates moved over two weeks.
