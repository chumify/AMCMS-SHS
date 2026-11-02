# Development demo accounts

In local development, the API creates its SQLite database and seeds these accounts
automatically on startup. No Supabase project or manual seed command is required.
To seed a configured PostgreSQL/Supabase database, run from the `backend` directory:

```powershell
python -m app.seed_demo_accounts
```

The script hashes the initial password before storing it and does not reset
passwords for accounts that already exist. Set `DATABASE_URL` to your PostgreSQL
connection string before running it against a hosted database.

Each account still using the initial password is required to change it after
sign-in. New accounts start with an unverified profile email; users can enter
and verify an email under **Account Settings** before password recovery.

Email verification and password recovery require SMTP configuration in
`backend/.env`. Copy `.env.example` to `.env`, then set `SMTP_HOST`,
`SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`,
`SMTP_USE_TLS` or `SMTP_USE_SSL`, and `APP_BASE_URL` to match your mail
provider and frontend address. The application reports an error if mail
delivery is unavailable rather than pretending a message was sent.

Sign in on the frontend using a student ID or account ID and the initial
password `Password123!`. Users are prompted to change this shared initial
password after their first sign-in.

## Run locally on Windows

Start the backend from one PowerShell terminal:

```powershell
cd .\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --reload-dir app --port 8000
```

Start the frontend from a second terminal:

```powershell
cd .\frontend
pnpm install
pnpm dev
```

Open `http://localhost:5173/login`. The backend stores local development data in
`backend\amcms.db`, which is created automatically and is excluded from Git.
Supabase/PostgreSQL is only needed when you want a hosted or shared database;
configure `DATABASE_URL` in `backend\.env` for that deployment.

## QR attendance flow

Teachers start an attendance session from **QR Attendance** and scan student
codes using the device camera. Students generate their personal QR from the
dashboard and show it to the teacher; students do not scan the teacher's
screen. A student QR is single-use, expires after 10 minutes, and is not
automatically renewed. Students must manually generate or renew a code for the
next class or after an expired/unreadable scan. Allow camera access in the
browser; camera access is supported on `localhost` and HTTPS.

| Portal | Name | Student/account ID | Assigned details |
|---|---|---|---|
| Student | Faith Manada | `202611001` | Grade 12 STEM Alpha; LRN `202611001` |
| Subject Teacher | Engr. Dylan Mejor | `TCH-001` | Faculty, Science & Mathematics |
| Class Adviser | Prof. Kyla Palenzuela | `ADV-001` | Grade 12 STEM Diamond |
| Registrar | Angel Cruz | `REG-001` | Registrar; Admission and DepEd SF2 |
| Guidance | Dr. May Jingco | `GDN-001` | Guidance Counselor; 4-Level Interventions |
| Principal | Dr. Chris Mendones | `PRI-001` | Senior High School Principal |
| Administrator | System Administrator | `ADM-001` | IT Admin; RBAC, Configuration & Audit Trail |

Staff account IDs are development identifiers because the account requirements
do not specify staff IDs. Replace them with institution-issued IDs before
deployment. Change the shared demo password before using the system outside
development or demonstration.

The supplied demo roster assigns Faith Manada to Grade 12 STEM Alpha and Prof.
Kyla Palenzuela to Grade 12 STEM Diamond. The seed data does not assign Kyla to
STEM Alpha or invent another adviser. Before testing Adviser review for Faith's
referrals, the school must provide and configure the authorized adviser
assignment for STEM Alpha. The System Administrator can manage confirmed
class-adviser assignments under **System & Configuration**.
