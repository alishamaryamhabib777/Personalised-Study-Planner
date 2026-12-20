# M4 Study Planner: verification results

Checks of the planner against the SRS, run on 19 December 2026 by Tahreem. Use these numbers in the evaluation report.

## Results

| Requirement | Target | Result | How it was measured |
|---|---|---|---|
| NFR-02 re-planning | Within 60 s of an attempt event | **0.04 s** typical (exam in 2 months, 90 min a day); **0.5 s** typical and **3.1 s** worst for a heavy plan (exam in 1 year, 240 min a day, 4,300 tasks, 150 attempts) | Real app (`create_app`), SQLite, attempts sent to `POST /api/planner/events` |
| FR-05 goal change | Remaining plan within 60 s | **0.7 s** for the heavy plan | Same run |
| NFR-02 dashboard | Loads within 3 s on 4 Mbps | **0.9 s**, 185 KB, no cache | Chrome throttled to 4 Mbps down, 1 Mbps up, 50 ms latency |
| NFR-10 accessibility | WCAG 2.1 AA, 360 px to 1920 px | **No problems found** on the dashboard and onboarding pages, at 360 px and 1280 px, light and dark mode; nothing scrolls sideways at 360 px | axe-core 4.14 automated check |
| AT-02 overall band | 6.5, 6.5, 5.5, 7.0 gives 6.5 | Passes | `backend/tests/planner/test_acceptance.py` |
| AT-05 re-planning | Only Tuesday onwards changes | Passes | Same file |
| AT-06 invalid event | Rejected, plan unchanged | Passes | Same file |

## Notes

- **Speed fix.** The first measurement found that a year-long plan took 23 s to re-plan, before any database work, because the scheduler rescanned the whole plan for every choice. It now keeps running indexes. The old and new code produced identical plans, task for task, for 80 simulated students. `test_year_long_plan_is_quick` stops the slowdown from coming back.
- **Automated accessibility checks find only part of the WCAG problems.** Keyboard use was designed in (the band charts are readable with the arrow keys, and every chart has a table view), but a manual check with a screen reader is still worth doing in the pilot.
- **NFR-10's "onboarding in under 5 minutes, unaided" needs real students.** Time it in the two-week pilot.

## Not yet verified

- **Postgres.** Everything above ran on SQLite. The production database is Cloud SQL Postgres, so the tests and the timing run should be repeated there before the pilot.
