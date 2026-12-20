# M1 design: Reading and Listening

Owner: Syed. The API is described in `backend/README.md`; this page covers the design and where each requirement is implemented and tested.

## Flow

```
/generate ─► passage or script ─► question writer ─► rule checks ─► validator agent
                                        ▲                               │
                                        └────── replace rejected ◄──────┤
                                                                        ▼
student ◄── questions without answers ◄── content_items ◄── accepted questions
   │
   └─► /submit ─► scorer ─► band ─► practice_sessions ─► POST /api/planner/events
```

## Requirements

Code paths are under `backend/app/modules/`, tests under `backend/tests/m1/`.

| Requirement (module plan) | Code | Tests |
|---|---|---|
| Passages of 700–900 words | `reading/generator.py` | `test_reading.py` |
| Five Reading question types (MVP) | `reading_listening/schemas.py`, `reading/generator.py` | `test_reading.py` |
| A validator agent rejects questions it cannot answer from the text; they are replaced | `reading_listening/chain.py` | `test_reading.py` |
| Listening Sections 1 and 4 (MVP) | `listening/generator.py` | `test_listening.py` |
| Several speakers; British, Australian and North American accents | `listening/tts.py`, `listening/config/voices.json` | `test_listening.py`, with a fake voice |
| Questions tied to timestamps | `listening/tts.py`, `listening/generator.py` | `test_listening.py` |
| Question time first, then the recording plays once | `frontend/src/components/m1/ListeningPractice.tsx` | Checked by hand in a browser |
| Spelling variants and word limits | `reading_listening/scoring.py` | `test_scoring.py` |
| Band conversion table in a config file | `reading_listening/bands.py`, `config/band_tables.json` | `test_scoring.py` |
| Accuracy and time per question type; evidence sentence for each answer | `reading_listening/sessions.py` | `test_submit.py` |
| Exactly one attempt event per session | `reading_listening/sessions.py` | `test_submit.py` |

## Decisions

| Decision | Reason |
|---|---|
| Scoring and band conversion are pure functions | They can be tested without a database, server or LLM |
| The LLM and text-to-speech sit behind small interfaces (`ChatModel`, `Synthesizer`) | Providers can be swapped, and tests use fakes |
| `payload` (shown) and `answer_key` (hidden) are separate columns | The answers cannot leak through the content endpoints by accident |
| Rule checks run before the validator agent | They are free and catch most malformed questions |
| The event is saved before it is sent | A planner failure does not lose the attempt; resending is safe because the planner ignores a repeated `session_id` |
| A set can be submitted once | The answers are shown afterwards, so a second try would inflate mastery |
| Short sets are scaled to 40 for the band, and marked as an estimate | The contract requires a band on every event; the team still has to confirm this rule |
| Passwords are in `user_credentials`, not `users` | The core schema stays as Tahreem designed it |

## Known limits

- Tried with real Gemini and Google speech on a few sets. Questions sometimes repeat a fact, and passages sometimes credit invented figures to real organisations.
- The length of Listening audio is approximate.
- The free-usage count (`app/usage.py`) covers only calls made through this app and its database.
- The band tables are approximate public conversions.
- Not built: map and plan completion, the other Reading types, and the full timed mock. Listening Sections 2 and 3 need an LLM and are not in the page's list yet.
- "Play once" is enforced in the page, not on the server.
- Without text-to-speech, the Listening script is sent to the browser to be read aloud, so a student could look it up. This also happens when the free allowance is used up.
