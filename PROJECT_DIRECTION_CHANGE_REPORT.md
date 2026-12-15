# Project Direction Change Report — ExamAssist

## 1. Previous application purpose
Aurora Chat was a general-purpose, single-agent, multi-provider AI chatbot with SSE streaming, conversation persistence (PostgreSQL), semantic personal memory (pgvector), and optional Tavily web search.

## 2. New application purpose
**ExamAssist — Your Academic Companion** is a domain-specific Student Examination FAQ & Study Assistant. It answers examination/academic procedure questions by retrieving verified FAQ records from PostgreSQL + pgvector and using the LLM to explain the retrieved information clearly.

## 3. Architecture changes (incremental, existing architecture preserved)
Preserved:
- Frontend: Next.js/React/TypeScript/Tailwind, existing UI layout/components, SSE streaming.
- Backend: FastAPI, LangChain, single-agent architecture, provider integrations (OpenAI/Gemini/Anthropic/OpenRouter), SSE.
- DB: PostgreSQL + pgvector, SQLAlchemy async, Alembic, conversations/messages/credentials/memories.

Added/modified:
- New `exam_faqs` table (academic knowledge base, separate from memories/messages).
- New `FAQService` for pgvector semantic FAQ retrieval.
- New agent tool `search_exam_faqs` (primary for exam questions).
- Agent prompt changed to ExamAssist behavior (FAQ-first, no invented official rules).
- FAQ seeding script + JSON dataset.
- Frontend branding/suggested prompts/source rendering updated for exam-assistant use.

## 4. New database table and migration
### Table: `exam_faqs`
- `id` (String UUID, PK)
- `question` (Text)
- `answer` (Text)
- `embedding` (pgvector `Vector(1536)`, must match embedding dimension)
- `category` (String, indexed)
- `keywords` (JSONB)
- `source` (String, source reference)
- `regulation_year` (String, nullable)
- `is_active` (Boolean, indexed/default true)
- `created_at`, `updated_at` (timestamps)

Indexes:
- `ix_exam_faqs_category`
- `ix_exam_faqs_is_active`
- `ix_exam_faqs_category_active` (category, is_active)
- `ix_exam_faqs_embedding_cosine` ivfflat (`vector_cosine_ops`) for similarity search

Migration:
- `backend/alembic/versions/0002_exam_faqs.py` (`0002_exam_faqs`, revises `0001_initial_phase3`)

## 5. FAQ dataset format
- JSON file: `backend/data/exam_faqs.json`
- Fields per record: `id`, `question`, `answer`, `category`, `keywords`, `source`, `regulation_year`, `is_active`
- Initial dataset contains **11 illustrative/sample FAQs** covering required categories (Registration, Attendance/Eligibility, CIE, SEE, Timetable, Hall Tickets, Results/Grading, Revaluation, Supplementary Exams, Academic Regulations).
- **Important:** sample answers are clearly labeled illustrative and must be replaced with verified official university/institution sources.

## 6. Seeding implementation
Script: `backend/scripts/seed_exam_faqs.py`

Capabilities:
- Reads FAQ JSON dataset
- Validates required fields
- Generates embeddings using configured embedding service/provider key (from workspace credentials)
- Upserts by stable FAQ `id` (repeatable; no duplicate inserts)
- Updates existing FAQ records on rerun
- Reports per-record success/failure and final summary
- `--dry-run` validates JSON without embedding/DB writes

## 7. Embedding and retrieval implementation
- Reused existing embedding service/config (`DEFAULT_EMBEDDING_PROVIDER`, `DEFAULT_EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS=1536`).
- `faq_service.py`:
  - embeds student query
  - pgvector cosine-distance similarity search on `exam_faqs`
  - filters `is_active=true`
  - optional category filter
  - configurable `top_k` (capped)
  - similarity threshold (uses configured threshold; simple keyword-overlap fallback when score is borderline)
  - returns question/answer/category/source/regulation_year/score
- Retrieval is independent from personal memory retrieval (`memory_service.py` remains separate).

## 8. Agent modifications
- Single LangChain agent preserved.
- Added tool: `search_exam_faqs` (`backend/app/agent/tools/faq.py`)
  - retrieves relevant FAQs via `FAQService`
  - returns verified FAQ context + source metadata
  - returns explicit `NO_RELEVANT_FAQ_FOUND` when nothing relevant
- Prompt updated (`backend/app/agent/prompts.py`) to ExamAssist behavior:
  - FAQ-first for exam questions
  - explain clearly in student-friendly language
  - cite/use source/category from retrieved FAQs
  - do not invent official rules/procedures
  - web search remains optional secondary (not primary for official exam rules)
  - personal memory remains separate
- SSE tool status includes "Searching exam FAQs..."

## 9. Frontend changes
Preserved dark UI/layout/components/streaming.

Updated:
- Branding: **ExamAssist — Your Academic Companion** (layout metadata, sidebar, header subtitle, welcome screen)
- Suggested exam prompts on welcome screen (click-to-send)
- Removed "Backend not connected yet" note; replaced with FAQ knowledge-base note
- Source rendering supports FAQ sources (category/question/source metadata) and web links
- Backend source type extended (`source_type/category/question/source`) while keeping existing `title/url/snippet`

## 10. API changes
- Added:
  - `GET /api/v1/faqs/categories`
  - `GET /api/v1/faqs/search?q=...&category=...&limit=...` (workspace header accepted; uses workspace embedding credential config)
- Existing chat SSE contract preserved; `final.sources` can now include FAQ metadata fields.
- No unrestricted public FAQ mutation endpoint added (seeding is via script).

## 11. Tests executed and results
### Backend (real PostgreSQL+pgvector test DB)
Command:
```bash
cd backend
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat_test \
CREDENTIAL_ENCRYPTION_KEY=MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY= \
pytest -q
```
Result: **31 passed**

New tests added:
- `tests/integration/test_faq_service.py` (FAQ retrieval returns relevant active FAQ, excludes inactive; embedding mocked, DB/vector real)
- `tests/unit/test_faq_seed_validation.py` (seed JSON validation)

Regression coverage still passing includes chat SSE, conversations, credentials, memory, providers, web search tool, etc.

### Frontend
Commands:
```bash
cd frontend
npm run lint
npm test
npm run build
```
Results: **lint pass**, **6 tests passed**, **build pass**

### Migration verification
```bash
cd backend
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat \
CREDENTIAL_ENCRYPTION_KEY=<fernet-key> \
alembic upgrade head
```
Result: **0002_exam_faqs applied successfully**.

### Seed script validation
```bash
cd backend
python scripts/seed_exam_faqs.py --dry-run
```
Result: **11/11 records validated**.

## 12. Known limitations
- FAQ dataset currently contains **illustrative/sample answers only** (clearly labeled). Replace with verified official institutional sources before real use.
- FAQ semantic retrieval requires embedding provider/model + provider API key configured (same embedding config pattern as memory). Without it, `search_exam_faqs` will return an error and the agent will respond with a transparent limitation.
- Real end-to-end chat answer quality with live LLM + real embeddings was not executed in this environment (no external API keys). Retrieval logic and DB integration were tested with mocks/real DB.
- Embedding dimension is fixed to 1536 in schema/migrations.
- No admin UI for FAQ management (by design; seeding script used).

## 13. Exact commands to seed FAQs and start the application

### Start DB
```bash
docker compose up -d postgres
```

### Backend env (`backend/.env`)
```env
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat
CREDENTIAL_ENCRYPTION_KEY=<fernet-key>
DEFAULT_EMBEDDING_PROVIDER=openai
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
```

### Migrate
```bash
cd backend
alembic upgrade head
```

### Configure provider key for embeddings (required for FAQ search/seeding)
- Start app, open Settings, configure/validate the embedding provider key (e.g. OpenAI) for workspace `local-workspace`.

### Seed FAQs (real embeddings)
```bash
cd backend
python scripts/seed_exam_faqs.py --workspace-id local-workspace --file data/exam_faqs.json
```

Dry-run validation only:
```bash
cd backend
python scripts/seed_exam_faqs.py --dry-run
```

### Run backend
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### Run frontend
```bash
cd frontend
cp .env.example .env.local   # if needed
npm install
npm run dev
```

Frontend `.env.local`:
```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_WORKSPACE_ID=local-workspace
```

## Verification flow (intended/implemented)
Student question → Frontend → FastAPI (`/api/v1/chat/stream`) → LangChain agent → `search_exam_faqs` tool → embedding generation → PostgreSQL/pgvector `exam_faqs` similarity search → retrieved FAQ context → LLM response → SSE streaming → frontend (answer + FAQ sources).
