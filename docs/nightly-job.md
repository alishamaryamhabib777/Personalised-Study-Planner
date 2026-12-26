# Nightly planner job: deployment spec

**For:** Alisha (GCP deployment and CI) · **From:** Tahreem (M4) · **Status:** proposed

The planner's overnight run must be scheduled in production. Today nothing runs it, so missed tasks are only moved when a student submits an attempt, and no content is prepared ahead of time. This spec asks for one Cloud Run job and one Cloud Scheduler trigger. No application code needs to change.

## What the command does

```
flask --app run.py planner nightly
```

For every student who has a study plan, the command checks the student's local time (from `users.timezone`). If it is between 02:00 and 05:59 there, and the student has not been processed today, it:

1. marks unfinished tasks from earlier days as missed and moves them to later days;
2. writes the "why this task" note for each of today's tasks;
3. calls `POST /api/{skill}/generate` (in-process) for each of today's tasks, so the content is ready when the student starts it;
4. saves the plan and sets `study_plan.last_nightly_on` to the student's local date.

It prints one line per student it processed: `u_…: ready, N without content`. A task left without content is not an error: its content is generated when the student starts it.

## Why hourly, and why it is safe to repeat

Students live in different time zones, so no single UTC time is "night" for everyone. Running **every hour** means each student is caught during their own 02:00 to 05:59 window.

Running the command more often than needed does no harm:

- A student already processed today (`last_nightly_on` = their local date) is skipped.
- A student outside their night window is skipped.
- Each student's work is committed separately, so if a run stops halfway, the students already done stay done, and the rest are picked up next hour, which is still inside their window.

## What to deploy

### 1. Cloud Run job

Use the same image, Cloud SQL connection, environment variables and secrets as the API service. The job calls the skill modules' `generate` code in-process, so it needs everything the API needs: the LLM settings and the Gemini key, plus `TTS_PROVIDER` and `AUDIO_BUCKET` once Listening audio is turned on in production.

Suggested step in `.github/workflows/ci-deploy.yml`, after "Deploy API":

```bash
NIGHTLY_JOB="${NIGHTLY_JOB:-ielts-planner-nightly}"
gcloud run jobs deploy "${NIGHTLY_JOB}" \
  --image="${IMAGE}" \
  --region="${REGION}" \
  --command=flask \
  --args=--app,run.py,planner,nightly \
  --add-cloudsql-instances="${CLOUD_SQL_INSTANCE}" \
  --set-env-vars="FLASK_CONFIG=prod,LLM_PROVIDER=${LLM_PROVIDER},LLM_MODEL=${LLM_MODEL}" \
  --set-secrets="DATABASE_URL=${DATABASE_SECRET}:latest,SECRET_KEY=${FLASK_SECRET}:latest,JWT_SECRET_KEY=${JWT_SECRET}:latest,GOOGLE_API_KEY=${GEMINI_SECRET}:latest" \
  --tasks=1 \
  --max-retries=0 \
  --task-timeout=3300
```

- `--tasks=1`: one process handles all students; the command is not written to be split across tasks.
- `--max-retries=0`: the next hourly run is the retry.
- `--task-timeout=3300` (55 minutes): keeps one run from overlapping the next. Two runs at once could process the same student twice before `last_nightly_on` is saved.

### 2. Cloud Scheduler trigger (one-time setup)

This does not need to be in the workflow; it only needs to exist once.

```bash
gcloud scheduler jobs create http ielts-planner-nightly-hourly \
  --location="${REGION}" \
  --schedule="0 * * * *" \
  --time-zone="Etc/UTC" \
  --http-method=POST \
  --uri="https://run.googleapis.com/v2/projects/${PROJECT_ID}/locations/${REGION}/jobs/ielts-planner-nightly:run" \
  --oauth-service-account-email="${SCHEDULER_SA}"
```

- Enable the Cloud Scheduler API first.
- `SCHEDULER_SA` is a service account with the Cloud Run Invoker role on the job.
- The schedule runs at minute 0 of every hour; the time zone does not matter, because the command uses each student's own time zone.

Please add the new names (`ielts-planner-nightly`, the scheduler job and its service account) to `docs/deployment.md`.

## How to check it works

1. **Force one student, any time of day:**
   `gcloud run jobs execute ielts-planner-nightly --region="${REGION}" --args=--app,run.py,planner,nightly,--user,u_<id> --wait`
   The log should show `u_<id>: ready, N without content`, and that student's tasks for today should get a `content_item_id`.
2. **Hourly run:** for the next day, check the job's executions in the console. Most runs print nothing (no student is in their night window); runs at the right hours print one line per student.
3. **Repeat safety:** execute the job twice in a row without `--user`. The second run should print nothing for students the first run processed.

## Cost and quota

- The hourly run is short when no student is due: it reads the plans and exits.
- Content generation uses the Gemini quota, about one call per planned task per student per day. Text-to-speech for Listening goes through the usage guard, which refuses calls past the free allowance; the task then gets its content when the student starts it.
- Cloud Scheduler gives a few jobs free per billing account; this is one job.

## Errors

If the run fails for one student, that student's changes are rolled back, the error is logged, and the run carries on with the next student. The student is tried again next hour, while it is still night for them. The log shows `u_…: failed, will retry next hour`. If any student failed, the command exits with code 1, so the Cloud Run execution shows as failed in the console. That is the signal to look at the logs.

## Questions for Alisha

- Is the API service account fine for the job, or do you want a separate one?
- Should the job's environment come from one shared list in the workflow, so the API and the job cannot drift apart?
