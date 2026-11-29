# Agent brief — Bisma Adil · M3 Speaking

> Two standalone deliverables: the Speaking module end-to-end, and the shared UI component library every page is built from. Neither blocks on anyone.

## Shared duty: UI component library + page layout

- Shared Next.js/TypeScript components + app shell: buttons, forms, cards, timers, audio player/recorder, band-score displays, calendar/list primitives
- Four modules build pages from these — consistency without each member re-implementing
- Ship early and version loosely: components should be usable before they're beautiful (teammates use placeholders until you land them)
- Document props/usage in the package README so the other three agents can adopt without asking you

## Module spec (from the plan)

### 1. Three-part exam simulator
- Extends existing AI speaking practice into the IELTS format, AI examiner voice
- **Part 1:** 4–5 min, familiar topics · **Part 2:** cue card, 1 min prep with notes box, up to 2 min speaking · **Part 3:** discussion following up on Part 2

### 2. Speech analysis pipeline
- Speech-to-text **with word timestamps** (Whisper or Google Speech-to-Text)
- Measurable features:
  - Fluency: words/minute, pauses >1s, filler words (`um`, `like`, `you know`), self-corrections
  - Vocabulary: distinct-word range, less-common words
  - Grammar: error count, sentence variety (from transcript)
  - Pronunciation: word-level recognition confidence as first proxy (dedicated model = stretch)

### 3. Band predictor and feedback
- Measured features + LLM judgment on transcript → band per criterion: **Fluency & Coherence, Lexical Resource, Grammatical Range & Accuracy, Pronunciation**
- Transcript shown with fillers, long pauses, errors highlighted + band-8 model answer
- Example feedback: "Fluency and Coherence 6.0 — 14 fillers and 6 long pauses in 2 minutes; aim for under 5."

## Your endpoints

`POST /api/speaking/generate` · `POST /api/speaking/submit`

Events use **`items: []` + `criteria` filled** — proposed codes `{"fc": …, "lr": …, "gra": …, "pr": …}` pending contract sign-off (see `docs/integration-contract.md`). `error_tags` e.g. `filler_words`, `long_pauses`.

## MVP vs stretch

- **MVP:** Parts 1–3 simulator; fluency metrics from transcript; four-criterion band estimate
- **Stretch:** phoneme-level pronunciation scoring; accent-aware feedback

## Start here

1. STT → fluency metrics pipeline (pure function on a transcript + timestamps — unit-testable with canned audio transcripts)
2. Part 2 cue-card flow (prep timer + record + score) — simplest complete slice
3. Band predictor (features + LLM judge → four criteria)
4. UI component library v1 (shell + primitives; other three are waiting on it)
5. Parts 1 & 3 simulator + examiner voice
6. Speaking practice pages using your own components

**Constraints reminder:** no commits without explicit permission · emit events per `docs/integration-contract.md` · audio files go to Cloud Storage, never the repo · STT needs an API key — flag to your human
