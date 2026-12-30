# Student Academic Assistant — Student Portal

Next.js student-facing portal for the Student Academic Assistant. Implemented
routes: login, dashboard, assistant, attendance, assignments, syllabus, and
profile.

## Stack

- Next.js (App Router) + React + TypeScript
- Tailwind CSS
- shadcn/ui
- Lucide React
- Recharts
- Fetch API (JSON + cookie auth + SSE/fetch streaming support)

## Local setup

Start PostgreSQL and Redis from the repository root:

```bash
docker compose up -d
```

Ensure the repository-root `.env` is configured from `.env.example`.
`DATABASE_URL` must use the same host port as `POSTGRES_PORT` (the sample
defaults both to `5432`).

Run the public student backend (port `8000`):

```bash
cd backend
PYTHONPATH=. .venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run the private admin backend (port `8001`) in another terminal:

```bash
cd backend
.venv/bin/uvicorn app.admin.main:app --host 127.0.0.1 --port 8001
```

Run the Student Portal (port `3000`):

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open <http://localhost:3000>. For the Admin Portal on port `3100`, see
`admin-frontend/README.md`.

## Environment

- `NEXT_PUBLIC_API_BASE_URL` — public student backend base URL (default:
  `http://localhost:8000`)

## Backend integration

- Centralized API config: `config/env.ts`
- Endpoint map: `lib/api/endpoints.ts`
- API client with `credentials: "include"` and CSRF header support:
  `lib/api/client.ts`
- SSE stream reader for the POST chat endpoint: `lib/api/sse.ts`
- Chat POST helper: `services/api/chat.ts`

Auth contract: HttpOnly cookies + CSRF cookie (`saa_csrf_token`) and the
`X-CSRF-Token` header for state-changing requests.

## Fonts

Local font files are included under `public/fonts/`. Google Sans Flex is wired
through `next/font/local` in `app/fonts.ts`; no external font CDN is used.

## Checks

```bash
npm run lint
npm run build
```
