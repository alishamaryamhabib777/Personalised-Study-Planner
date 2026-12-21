# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Adult self-study learners preparing for the IELTS exam on their own. They use a laptop or a phone, in short daily sessions over several weeks before their exam date.

## Product Purpose

Fenzo IELTS is a complete AI preparation track for all four IELTS skills: Reading, Listening, Writing and Speaking. Every practice attempt updates the learner's estimated band and sub-skill mastery, and a study planner re-balances the following days around their weakest sub-skills. Success means a learner follows the plan and their band estimates move towards their target before the exam.

## Positioning

One loop ties the four skills together: attempt → band and sub-skill update → weakness diagnosis → re-planned tasks → targeted content generated for the learner → next attempt. A question bank or a single-skill tool cannot offer this.

## Operating Context

- A learner sets a goal (target band, exam date, minutes per day, days off) during onboarding, then takes a starting test in each skill.
- The dashboard shows today's tasks with a reason for each, the next two weeks, band trajectories, Speaking criteria and a score prediction.
- Practice screens: Reading passages with questions; Listening recordings (Google voices, or the browser voice when unavailable); Writing Task 1 charts and Task 2 essays; Speaking Parts 1 to 3, recorded or typed.
- Results show a band, criterion bands, per-question evidence, feedback and, when AI is available, a model answer.
- A Usage page shows how much of the free Google speech allowance is left this month.
- Long AI requests are normal: generating a set can take 10 seconds to 2 minutes.

## Capabilities and Constraints

- Software Engineering course project by a team of four; each member owns a module (Reading and Listening, Writing, Speaking, Planner) and the shared UI library is owned by Bisma.
- Next.js and TypeScript frontend; Flask backend; Google Gemini (free tier) for generation and scoring.
- Band scores are 0 to 9 in 0.5 steps and are always practice estimates, not official results.
- The app must keep working without AI or speech services, using sample content, rule-based scoring, the browser voice and typed answers.
- Google speech services stop at the free monthly allowance; no feature may spend money.

## Brand Commitments

- The product name is Fenzo (shown as "Fenzo IELTS"). No logo, colours or fonts are fixed.

## Evidence on Hand

- No testimonials, learner numbers, pass rates or accuracy figures exist. Do not invent any.
- The final evaluation (band error against human-marked samples, a two-week pilot) has not run yet.

## Product Principles

1. Every screen moves the learner towards their next practice task.
2. Honest estimates: bands and predictions are labelled as estimates, and missing data is shown as missing.
3. Progress should feel visible and motivating, without inventing achievements.
4. Practice must still work when AI or speech services are unavailable.

## Accessibility & Inclusion

Standard good practice: readable contrast in light and dark modes, full keyboard use, screen-reader labels, and layouts that work on phones and slow connections.
