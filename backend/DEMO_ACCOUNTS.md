# Development demo accounts

In local development, the API creates its SQLite database and seeds these accounts
automatically on startup. No Supabase project or manual seed command is required.
To seed a configured PostgreSQL database, run from the `backend` directory:

```powershell
python -m app.seed_demo_accounts
```

The script hashes the initial password before storing it and does not reset
passwords for accounts that already exist. When `AUTH_PROVIDER=supabase`, it also
creates confirmed Supabase Auth identities for demo accounts that do not already
exist, then stores their Auth IDs in the AMCMS users table.

Each account still using the initial password is required to change it after
sign-in. New accounts start with an unverified profile email; users can enter
and verify an email under **Account Settings** before password recovery.

Email verification and password recovery require an email provider configured
in `backend/.env`. For Resend, set `EMAIL_PROVIDER=resend`, `RESEND_API_KEY`,
and `RESEND_FROM_EMAIL` to an address on a domain verified in Resend. Keep the
API key server-side. Resend can deliver to users on any email domain. Set
`APP_BASE_URL` to the frontend address so verification links return to AMCMS.

Alternatively, set `EMAIL_PROVIDER=smtp` and configure `SMTP_HOST`,
`SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, and
`SMTP_USE_TLS` or `SMTP_USE_SSL`. The application reports an error if mail
delivery is unavailable rather than pretending a message was sent.

Sign in on the frontend using a student ID or account ID and the initial
password `Password123!`. Users are prompted to change this shared initial
password after their first sign-in.

## Run locally on Windows

Start the backend from one PowerShell terminal:

```powershell
cd .\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --reload-dir app --port 8000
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

## QR attendance flow`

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
| Class Adviser | Prof. Kyla Palenzuela | `ADV-001` | Grade 12 STEM Alpha |
| Registrar | Angel Cruz | `REG-001` | Registrar; Admission and DepEd SF2 |
| Guidance | Dr. May Jingco | `GDN-001` | Guidance Counselor; 4-Level Interventions |
| Principal | Dr. Chris Mendones | `PRI-001` | Senior High School Principal |
| Administrator | System Administrator | `ADM-001` | IT Admin; RBAC, Configuration & Audit Trail |

Staff account IDs are development identifiers because the account requirements
do not specify staff IDs. Replace them with institution-issued IDs before
deployment. Change the shared demo password before using the system outside
development or demonstration.

The supplied demo roster assigns both Faith Manada and Prof. Kyla Palenzuela to
Grade 12 STEM Alpha so referral review can be tested immediately. The demo seed
does not configure intervention policy; the System Administrator must configure
at least one school-approved intervention level under **System & Configuration**
before Guidance can endorse a case.

## Use Supabase for hosted testing

Supabase provides the hosted PostgreSQL database, Supabase Auth for user
credentials and sessions, and private Storage for submitted requirements and
generated Admission Slip PDFs. PostgreSQL itself is not the sign-in service.
The backend maps each Supabase Auth UUID to an AMCMS user record and continues
to enforce AMCMS roles from PostgreSQL.

1. Create a Supabase project and enable the Email provider under **Authentication
   → Providers**. In Project Settings, copy the project URL, the legacy `anon`
   key, and the `service_role` key. The anon key is used only by the backend;
   never put the `service_role` key in frontend code or commit it.
2. Create a **private** Storage bucket named `private-documents`. Set its upload
   limit to at least 10 MB and allow PDF, JPEG, and PNG files. The backend uses
   its service-role key to upload and download files only after checking the
   signed-in user's AMCMS role and ownership.
3. In Supabase **Connect**, copy the PostgreSQL **Session pooler** connection
   string for your project. Use the `postgresql+psycopg2://` SQLAlchemy scheme,
   keep `sslmode=require`, and URL-encode special characters in the database
   password. See [Supabase PostgreSQL connections](https://supabase.com/docs/guides/database/connecting-to-postgres).
4. Copy `backend/.env.example` to `backend/.env` and set:

   ```dotenv
   DATABASE_URL=postgresql+psycopg2://postgres.<project-ref>:<encoded-password>@<session-pooler-host>:5432/postgres?sslmode=require
   AUTH_PROVIDER=supabase
   DOCUMENT_STORAGE_BACKEND=supabase
   SUPABASE_URL=https://<project-ref>.supabase.co
   SUPABASE_KEY=<anon-key>
   SUPABASE_SERVICE_KEY=<service-role-key>
   SUPABASE_STORAGE_BUCKET=private-documents
   APP_ENV=development
   APP_BASE_URL=https://<your-frontend-host>
   CORS_ORIGINS=https://<your-frontend-host>
   APP_DEBUG=false
   ```

   Keep the full database URL and both Supabase keys on the backend only. For
   production, use a unique `JWT_SECRET_KEY`, configure SMTP for the AMCMS
   email-verification and password-reset links, and set `APP_ENV=production`.
5. From `backend`, run `python -m app.seed_demo_accounts`. This creates the
   application schema, inserts the demo roster, and provisions/links the demo
   identities in Supabase Auth. The database and identity setup is idempotent;
   it does not reset passwords for existing accounts.
6. Deploy the FastAPI backend and set `CORS_ORIGINS` to the exact frontend
   origin(s). For a separately hosted frontend, set
   `frontend/.env` to `PUBLIC_API_BASE_URL=https://<your-backend-host>/api`
   before building. Leave it empty for local development, where Vite proxies
   `/api` to `http://127.0.0.1:8000`.

The backend applies SQLAlchemy table creation and forward-only schema upgrades
at startup. Supabase Auth admin and Storage operations are server-side only;
the frontend never receives the service-role key or direct storage URLs.

## Test the student-requirement and Admission Slip flow

1. Sign in as `ADM-001`, open **System & Configuration**, and configure at
   least one intervention level using the school's approved test policy.
2. Sign in as teacher `TCH-001`. Start QR attendance for Grade 12 STEM Alpha.
   As student `202611001`, generate the student QR from the dashboard and have
   the teacher scan it. Finalize a second same-subject absence in another
   attendance session to create the referral.
3. Sign in as adviser `ADV-001`, open **Adviser Referral Review**, and request
   a `Medical Certificate` or `Parent/Guardian Explanation Letter` for the
   case. Sign in as the student and upload a PDF, JPG, or PNG from **My
   Attendance Cases**.
4. The adviser downloads and accepts the submission, verifies the referral,
   then forwards it to Guidance. Guidance records its review, accepts the
   document, records an intervention, and endorses the case.
5. Sign in as registrar `REG-001`, open **Admission Slip Processing**, confirm
   the eligibility checklist is clear, and issue the PDF. The student can then
   download the issued slip from **My Attendance Cases**.

The student can upload files up to 10 MB. Missing documents, unreviewed
submissions, unconfigured intervention levels, or incomplete endorsements are
reported as blockers and prevent Registrar issuance.
