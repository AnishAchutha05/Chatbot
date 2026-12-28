# Student Academic Assistant — Frontend (Scaffold)

This folder contains the **Student Portal frontend scaffold** (Layer 7 setup only).  
No application UI/business flows are implemented yet.

## Stack
- Next.js (App Router) + React + TypeScript
- Tailwind CSS
- shadcn/ui
- Lucide React
- Recharts
- Fetch API (JSON + cookie auth + SSE/fetch streaming support)

## Setup
```bash
npm install
cp .env.example .env.local
npm run dev
```

## Environment
- `NEXT_PUBLIC_API_BASE_URL` — FastAPI backend base URL (default: `http://localhost:8000`)

## Backend integration (prepared)
- Centralized API config: `config/env.ts`
- Endpoint map (existing backend contracts): `lib/api/endpoints.ts`
- API client with `credentials: "include"` and CSRF header support: `lib/api/client.ts`
- SSE stream reader for POST chat endpoint: `lib/api/sse.ts`
- Chat POST helper (SSE response): `services/api/chat.ts`

Auth contract (existing backend): HttpOnly cookies + CSRF cookie (`saa_csrf_token`) and `X-CSRF-Token` header for state-changing requests.

## Font files (manual)
Place your provided local font files in:
- `public/fonts/` (see `public/fonts/README.md`)

Do not use external font CDNs. Actual Davinci / Google Sans Flex files will be added manually later.

## Structure (prepared for next phase)
- `app/(student)/{assistant,dashboard,attendance,assignments,syllabus,profile}` (route placeholders)
- `components/`, `features/`, `hooks/`, `services/`, `lib/`, `types/`, `config/`, `public/`

## Checks
```bash
npm run lint
npm run build
```
