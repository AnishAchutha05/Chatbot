# Private Admin Portal

Separate, local-only administration console for the Student Academic Assistant.
It is intentionally independent from the public Student Portal (`frontend/`):
its own Next.js app, dependencies, environment, API origin and private backend
entry point (`backend/app/admin/main.py`). Admin routes are **not** mounted in
the public backend (`backend/app/main.py`) and never exposed through public
Student APIs.

## Local setup

1. Start PostgreSQL and Redis (the repository's `docker-compose.yml` is sufficient).
2. From `backend/`, configure the environment (see `.env.example`):
   - `ADMIN_CORS_ORIGINS=http://localhost:3100,http://127.0.0.1:3100`
   - optionally `ADMIN_JWT_SECRET_KEY` (otherwise derived from `JWT_SECRET_KEY`)
   - optionally `ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES` (default 60)
3. Provision a local admin account with Argon2id hashing (there is no public
   admin registration and no default credential):

   ```bash
   cd backend
   .venv/bin/python -m app.admin.provision --username coordinator
   # or non-interactive:
   printf '%s\n' "$ADMIN_PASSWORD" | .venv/bin/python -m app.admin.provision --username coordinator --password-stdin
   # rotate an existing admin password (invalidates active admin sessions):
   .venv/bin/python -m app.admin.provision --username coordinator --update
   ```

4. Run the private admin backend on port 8001:

   ```bash
   cd backend
   .venv/bin/uvicorn app.admin.main:app --host 127.0.0.1 --port 8001
   ```

5. Run the admin frontend on port 3100:

   ```bash
   cd admin-frontend
   cp .env.example .env.local   # NEXT_PUBLIC_ADMIN_API_URL=http://localhost:8001
   npm install
   npm run dev
   ```

   Open <http://localhost:3100>. The public Student Portal continues to run on
   port 3000 against the public API on port 8000, unaffected.

## Sections

- Dashboard — real totals, branch distribution, attendance overview, upcoming
  assignments, pending password-reset requests and recent admin activity.
- Students — search/filter, create, edit, view enrollments, account
  status/credential provisioning and delete.
- Subjects — create/edit/delete and manage student enrollments per subject.
- Attendance — filter by student/subject and upsert attended/total classes
  (attended can never exceed total).
- Assignments — create/update/delete, inspect per-student derived statuses.
- Syllabus — upload PDF syllabi through the real
  `POST /internal/syllabus/ingest` Docling/chunking/embedding pipeline and
  activate a version (one active version per subject/year).
- Password Resets — approve with a new password (hashed, sessions revoked) or
  reject; both attributed to the resolving admin.
- Audit Logs — read-only filtered log of admin activity (no secrets).

## Auth & security notes

- Admin JWTs use a separate `admin_access` token type, `saa-admin`
  audience/issuer and `admin` scope, sent only as an HttpOnly
  `saa_admin_access_token` cookie. Admin tokens are rejected by the Student API
  and student tokens are rejected by the admin API.
- Mutations require the admin CSRF cookie value in `X-CSRF-Token`; login also
  validates a pre-auth CSRF cookie/header pair and is rate limited.
- Admin sessions are maintained in a process-local registry keyed by JWT `jti`
  with a password-hash fingerprint. Logout, admin password rotation and backend
  restart invalidate sessions. The private admin backend is designed for a
  single local process; multi-worker deployment would require shared session
  storage.
- Schema reuse: existing tables/models are used as-is with no new migration.
