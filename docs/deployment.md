# CI and Google Cloud deployment

The GitHub Actions workflow at `.github/workflows/ci-deploy.yml` runs backend
lint/tests and frontend type/build checks on pull requests and pushes to `main`.
It deploys the Flask API and Next.js frontend to Cloud Run only when the
`GCP_PROJECT_ID` repository variable is configured.

## One-time GCP setup

1. Create a Google Cloud project, enable billing, and enable Cloud Run,
   Artifact Registry, Cloud Build, Cloud SQL Admin, and Secret Manager APIs.
2. Create a Cloud SQL PostgreSQL instance and a database/user for the app.
   Store a SQLAlchemy URL in Secret Manager named `database-url` by default,
   using the Cloud SQL Unix socket, for example:
   `postgresql+psycopg://USER:PASSWORD@/DATABASE?host=/cloudsql/PROJECT:REGION:INSTANCE`.
3. Create Secret Manager secrets `flask-secret-key`, `jwt-secret-key`, and
   `gemini-api-key`. Use strong, unique values; do not put credentials in the
   repository. Grant the Cloud Run runtime service identity Secret Manager
   Secret Accessor and Cloud SQL Client permissions.
4. Create a Google service account for GitHub Actions with permission to deploy
   Cloud Run services/jobs, push Artifact Registry images, attach Cloud SQL,
   and act as the Cloud Run runtime identity. Add its JSON key as the GitHub
   Actions secret `GCP_SA_KEY`.
5. In GitHub repository **Settings → Secrets and variables → Actions**, add
   these repository variables:

   | Variable | Example |
   |---|---|
   | `GCP_PROJECT_ID` | `my-ielts-project` |
   | `GCP_REGION` | `us-central1` |
   | `GCP_ARTIFACT_REPOSITORY` | `ielts` |
   | `CLOUD_SQL_INSTANCE` | `my-ielts-project:us-central1:ielts-db` |
   | `LLM_PROVIDER` | `google` |
   | `LLM_MODEL` | `gemini-2.0-flash` |

   Optional names for services, the migration job, and Secret Manager secrets
   default to `ielts-api`, `ielts-web`, `ielts-db-migrate`, `database-url`,
   `flask-secret-key`, `jwt-secret-key`, and `gemini-api-key`.
6. Ensure the `GCP_SA_KEY` service account can create Artifact Registry
   repositories, or create the configured repository before the first deploy.
   Push to `main`; the deploy job runs after both CI jobs pass.

The migration job applies `flask --app run.py db upgrade` before deploying the
API. The API and frontend are separate public Cloud Run services; application
routes still require user authentication. If the GCP variables are not set,
CI still runs, but deployment is skipped.

## Local container checks

From the repository root:

```powershell
docker build -f backend/Dockerfile -t ielts-api:local backend
docker build -f frontend/Dockerfile --build-arg API_URL=http://127.0.0.1:5000 -t ielts-web:local frontend
```
