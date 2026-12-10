# AMCMS Deployment and Test Guide

## Local development

### Backend

Python 3.12 is recommended for all pinned dependencies.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Local SQLite is the default database.

### Frontend

```bash
cd frontend
corepack pnpm install
corepack pnpm dev
```

Open `http://localhost:5173/login`.

## Demo accounts

Reset development demo passwords explicitly:

```bash
cd backend
python -m app.seed_demo_accounts --reset-demo-passwords
```

Documented demo password: `Password123!`

Change the password immediately after login. The reset command is intended only for development and demo environments.

## Supabase/PostgreSQL deployment

1. Create a private Supabase Storage bucket named `private-documents`.
2. Enable the Supabase Email provider if hosted authentication is used.
3. Use a PostgreSQL `postgresql+psycopg2://` Session Pooler URL.
4. Copy `backend/.env.example` to `backend/.env` and configure:

```dotenv
DATABASE_URL=postgresql+psycopg2://...
AUTH_PROVIDER=supabase
DOCUMENT_STORAGE_BACKEND=supabase
SUPABASE_URL=https://<project>.supabase.co
SUPABASE_KEY=<anon-key>
SUPABASE_SERVICE_KEY=<service-role-key>
SUPABASE_STORAGE_BUCKET=private-documents
JWT_SECRET_KEY=<long-random-secret>
APP_ENV=production
APP_DEBUG=false
APP_BASE_URL=https://<frontend-domain>
CORS_ORIGINS=https://<frontend-domain>
```

Never expose `SUPABASE_SERVICE_KEY` or `JWT_SECRET_KEY` to frontend code.

## Deploy the backend on SnapDeploy

Create a deployment from the AMCMS-SHS repository and set:

- Root directory: `/backend`
- Dockerfile path: `Dockerfile`
- Build context: `.`
- Start command: leave blank to use the Dockerfile command

The image uses Python 3.12 and listens on `0.0.0.0` using SnapDeploy's `PORT`
environment variable (default `8000`). Do not upload or copy `backend/.env`; set
each value in SnapDeploy's environment/secrets settings instead.

Configure these backend variables:

```dotenv
DATABASE_URL=postgresql+psycopg2://<pooler-user>:<encoded-password>@<pooler-host>:5432/postgres?sslmode=require
AUTH_PROVIDER=local
DOCUMENT_STORAGE_BACKEND=supabase
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_KEY=<publishable-key>
SUPABASE_SERVICE_KEY=<secret-service-role-key>
SUPABASE_STORAGE_BUCKET=private-documents
JWT_SECRET_KEY=<long-random-secret>
APP_ENV=production
APP_DEBUG=false
APP_BASE_URL=https://<frontend-domain>
CORS_ORIGINS=https://<frontend-domain>
EMAIL_PROVIDER=resend
RESEND_API_KEY=<resend-api-key>
RESEND_FROM_EMAIL=AMCMS <no-reply@your-verified-domain.com>
```

Keep `AUTH_PROVIDER=local` when using the Google OAuth exchange flow: Supabase
proves the Google identity, and FastAPI issues the AMCMS session token. Set
`SUPABASE_KEY` to the project's publishable key. The service key is needed here
for private Supabase Storage; it must remain a backend-only secret. Verify the
sender domain with Resend before sending verification or password-reset email.

The Docker build intentionally excludes `.env`, the local SQLite database,
private local files, tests, and the migration utility. The Supabase Storage
bucket must exist before enabling `DOCUMENT_STORAGE_BACKEND=supabase`.

## Frontend deployment

Set:

```dotenv
PUBLIC_API_BASE_URL=https://<backend-domain>/api
```

Build:

```bash
cd frontend
corepack pnpm install
corepack pnpm build
```

Deploy the generated SvelteKit output using the selected hosting adapter. Configure the backend CORS origin and API URL exactly.

## Backend production launch

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

For multiple workers, provide an external PostgreSQL database and configure session cleanup at the application or scheduler level.

## Validation

Backend tests:

```bash
cd backend
python -m pytest -q
```

Frontend checks:

```bash
cd frontend
corepack pnpm check
corepack pnpm build
```

Backend health:

```bash
curl https://<backend-domain>/api/health
```

## Required end-to-end tests

1. Reset or create demo accounts.
2. Log in as all seven roles.
3. Teacher starts a session for an assigned class and subject.
4. Student generates a QR and renews it.
5. Teacher scans a valid QR: expect `present` or `late`.
6. Replay the same QR: expect rejection.
7. Close the session: unscanned enrolled students become absent.
8. Confirm absence notifications reach the student and teacher.
9. Create a second absence: confirm adviser referral and student/adviser notifications.
10. Create a third absence: confirm Principal escalation and notifications.
11. Adviser reviews documents and forwards to Guidance.
12. Guidance documents an intervention and endorses the case.
13. Registrar checks eligibility and issues an Admission Slip.
14. Student downloads the issued slip.
15. Verify audit logs and role authorization for every protected action.
