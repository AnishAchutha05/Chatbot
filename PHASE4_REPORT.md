# Phase 4 Report — Frontend–Backend Integration (Aurora Chat)

## Summary
Phase 4 connects the existing Next.js frontend to the existing FastAPI backend (Phase 2/3) for real chat streaming, conversation persistence, provider configuration/model discovery, and Tavily configuration. The UI design/layout was preserved; integration was added incrementally.

## Integration architecture
- **Frontend (Next.js/React)** → centralized API client (`frontend/src/lib/api.ts`)
- **Backend (FastAPI)** → existing `/api/v1` endpoints
- **Agent/tools (LangChain)** → existing single-agent backend
- **DB (PostgreSQL + pgvector)** → existing Phase 3 persistence
- **Workspace scoping:** frontend sends `X-Workspace-Id` on every API/SSE request (`NEXT_PUBLIC_WORKSPACE_ID`, default `local-workspace`)

## API endpoints connected
### Chat (SSE)
- `POST /api/v1/chat/stream`
  - Sends: `message`, `conversation_id` (or null), `provider`, `model`, `options.web_search`
  - Consumes SSE events: `start`, `status`, `tool_start`, `tool_end`, `token`, `final`, `error`

### Conversations (PostgreSQL-backed)
- `GET /api/v1/conversations`
- `GET /api/v1/conversations/{id}`
- `DELETE /api/v1/conversations/{id}`
- (Create happens through chat stream when `conversation_id` is null; backend persists conversation/messages)

### Providers / models / credentials
- `GET /api/v1/providers`
- `POST /api/v1/providers/{provider}/validate`
- `POST /api/v1/providers/{provider}/configure` (backend endpoint available; UI uses validate flow which stores validated key server-side)
- `GET /api/v1/providers/{provider}/models`

### Tavily
- `GET /api/v1/settings/tavily`
- `POST /api/v1/settings/tavily/validate`
- `POST /api/v1/settings/tavily/configure` (backend endpoint available)

## Frontend components/files modified
- `frontend/src/lib/api.ts` (new): centralized fetch wrapper, error parsing, typed API calls, SSE streaming parser
- `frontend/src/app/page.tsx`: replaced mock/local-only flow with backend integration (load conversations/providers/tavily, stream chat, persist via backend)
- `frontend/src/lib/storage.ts`: now stores UI preferences only (no conversation/message DB in localStorage)
- `frontend/src/lib/types.ts`: kept UI types; used with backend-mapped data
- `frontend/src/components/ChatInput.tsx`: sends `web_search` option with message
- `frontend/src/components/ChatWorkspace.tsx`: passes web search option through
- `frontend/src/components/SettingsModal.tsx`: supports dynamic model loading + real validation states
- `frontend/src/components/ModelSelector.tsx`: uses backend-loaded models (no static list as source of truth)
- `frontend/src/components/ApiKeyInput.tsx`: copy updated for real validation/save flow
- `frontend/.env.example` (new): backend URL + workspace ID

## SSE implementation details
- Uses `fetch()` + `ReadableStream` reader (POST SSE endpoint compatible)
- Parses SSE frames incrementally across chunks
- Normalizes CRLF and splits on blank line (`\n\n`)
- Reads `event:` and `data:` lines, JSON-parses payload
- Uses payload `type` (fallback to SSE event name)
- Handles event types:
  - `start`: binds real conversation ID/message stream
  - `status` / `tool_start` / `tool_end`: updates UI status/notice
  - `token`: appends content progressively to assistant message
  - `final`: finalizes content + sources, refreshes conversation list
  - `error`: shows safe error and stops streaming state
- Supports cancellation via `AbortController` (Stop button)

## Conversation persistence behavior
- Conversations list is loaded from backend on app load.
- Conversation messages are loaded from backend when a conversation is selected.
- Sending a message streams assistant output and backend persists messages/conversation.
- Page refresh reloads conversations/messages from PostgreSQL-backed backend.
- Delete removes conversation via backend and updates UI.
- localStorage is no longer used as the primary conversation/message store (prefs only: sidebar, active provider/model selection status, active conversation id, workspace id, tavily configured flag).

## Provider integration
- Provider status loaded from backend (`/providers`)
- API key validation via backend (`/providers/{provider}/validate`) with real provider validation on backend
- Models loaded dynamically from backend (`/providers/{provider}/models`) after validation / when settings opened
- Active provider/model shown in header and used in chat requests
- Raw API keys are not persisted in browser storage (kept only in component memory while typing)

## Tavily integration
- Tavily status loaded from backend (`/settings/tavily`)
- Tavily key validation via backend (`/settings/tavily/validate`)
- Web Search toggle in chat input sends `options.web_search` in chat request
- Backend enforces Tavily configuration/permission; frontend shows returned errors clearly

## Tests executed and results
### Frontend
- `npm run lint` ✅ (passes; Next.js lint command deprecation notice shown)
- `npm run build` ✅ (passes)

### Backend (regression check)
- `pytest -q` ✅ **23 passed** (PostgreSQL+pgvector test DB)

## Manual verification results
- **Code-level verification completed:** endpoint contracts matched against backend schemas/routes; frontend wired to real API/SSE handlers; build/lint/tests pass.
- **Not fully end-to-end verified with real provider/Tavily credentials in this environment:** no real OpenAI/Gemini/Anthropic/OpenRouter/Tavily API keys were available for live external calls.
- **DB-backed persistence path is implemented and backend-tested** (conversation/message/memory/credential persistence tests passing), but a full browser+real-provider manual chat session was not executed here.

## Known limitations
- Frontend currently assumes a single workspace ID (env/local default) and does not expose workspace switching UI.
- Provider model list is fetched from backend but not cached with advanced TTL/invalidation.
- Chat streaming uses `fetch` streaming (good for POST+headers); if deployed behind proxies that buffer SSE, proxy config must disable buffering.
- No authenticated multi-user session model yet (workspace header is dev-scoped).
- Real provider/Tavily responses depend on valid external credentials and provider availability.

## Exact commands to run the complete application
### 1) Start PostgreSQL + pgvector
From repo root:
```bash
docker compose up -d postgres
```

### 2) Configure backend env
```bash
cd backend
cp .env.example .env
```
Set at least in `backend/.env`:
```env
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat
CREDENTIAL_ENCRYPTION_KEY=<fernet-key>
DEFAULT_EMBEDDING_PROVIDER=openai
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
```
Generate key:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 3) Run migrations and backend
```bash
cd backend
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 4) Configure frontend env and run frontend
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```
`frontend/.env.local`:
```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_WORKSPACE_ID=local-workspace
```

### 5) Manual verification checklist
- Open app, configure provider key in Settings, validate, select model
- Configure Tavily key (optional) and toggle Web Search
- Send a message and confirm streaming response
- Refresh page and confirm conversation persists
- Delete conversation and confirm removal
