# Phase 3 Report — Database Implementation (Aurora Chat)

## Summary
Phase 3 adds PostgreSQL + pgvector persistence to the existing FastAPI/LangChain backend while preserving the Phase 2 API contracts and single-agent architecture.

## Database architecture implemented
- **PostgreSQL** as the primary datastore
- **pgvector** extension for semantic memory embeddings
- **SQLAlchemy 2.x (async)** ORM + async sessions (`asyncpg`)
- **Alembic** migrations (schema managed via migrations, not `create_all()` in app runtime)
- **Fernet encryption** (`cryptography`) for API credentials at rest

## Tables and relationships
### `workspaces`
- `id` (PK, string, matches `X-Workspace-Id`)
- `name`, `created_at`, `updated_at`
- Parent for conversations, memories, credentials

### `conversations`
- `id` (PK), `workspace_id` (FK -> workspaces, CASCADE), `title`, `provider`, `model`, `created_at`, `updated_at`
- Index: `workspace_id`
- Relationship: one workspace -> many conversations; one conversation -> many messages

### `messages`
- `id` (PK), `conversation_id` (FK -> conversations, CASCADE), `role`, `content`, `metadata` (JSONB), `created_at`
- Indexes: `conversation_id`, (`conversation_id`, `created_at`)
- Stores full conversation history (user/assistant/tool-capable role field). Messages are not auto-converted to memories.

### `memories` (semantic long-term memory)
- `id` (PK), `workspace_id` (FK -> workspaces, CASCADE), `content`, `embedding` (`vector(1536)`), `metadata` (JSONB), `source_conversation_id` (FK -> conversations, SET NULL, nullable), `created_at`, `updated_at`
- Indexes: `workspace_id`, (`workspace_id`, `created_at`)
- Vector index: `ivfflat` on `embedding` using `vector_cosine_ops` (`ix_memories_embedding_cosine`)

### `credentials`
- `id` (PK), `workspace_id` (FK -> workspaces, CASCADE), `provider`, `encrypted_api_key`, `validation_status`, `created_at`, `updated_at`
- Unique constraint: (`workspace_id`, `provider`)
- Indexes: `workspace_id`, (`workspace_id`, `provider`)
- Supports provider credentials (`openai`, `gemini`, `anthropic`, `openrouter`) and `tavily`

## Migration details
- Alembic configured in `backend/alembic/` (`alembic.ini`, `alembic/env.py`)
- Initial migration: `backend/alembic/versions/0001_initial_phase3.py`
- Migration creates `vector` extension and all Phase 3 tables/indexes
- Verified by running: `alembic upgrade head` (success)

## Memory implementation
- Replaced Phase 2 unavailable memory placeholder with `PgVectorMemoryService` (`app/services/memory_service.py`)
- `store_memory`:
  - stores one selected memory record (no chunking)
  - generates embedding before insert
  - workspace-scoped
  - simple duplicate guard (same workspace + same content)
- `retrieve_memory`:
  - embeds query
  - performs cosine-distance similarity search in pgvector
  - workspace-filtered (`WHERE workspace_id = ...`)
  - supports `top_k` and similarity threshold (`MEMORY_TOP_K`, `MEMORY_SIMILARITY_THRESHOLD`)
- Agent tools (`store_memory`, `retrieve_memory`) now call the real DB-backed memory service
- Agent still decides dynamically when to call memory tools (no auto-memory on every message)

## Embedding configuration
- Embedding config is independent from chat LLM provider selection
- Env vars:
  - `DEFAULT_EMBEDDING_PROVIDER` (`openai` or `gemini`)
  - `DEFAULT_EMBEDDING_MODEL`
  - `EMBEDDING_DIMENSIONS` (default 1536)
- Embedding API key is resolved from the configured embedding provider's stored workspace credential (explicit config; no silent provider switching)
- Dimension mismatch is validated and raises a clear error
- Default migration vector dimension is 1536; changing dimensions requires migration/schema alignment (documented)

## Credential encryption implementation
- `app/core/security.py` uses Fernet (authenticated encryption)
- `CREDENTIAL_ENCRYPTION_KEY` required (env var)
- Keys encrypted before DB write; decrypted only internally when needed
- No plaintext API keys stored
- No API key values returned in API responses
- No credential logging added
- Missing/invalid encryption key fails safely with configuration error

## Updated services and API routes
- Replaced in-memory credential store with DB-backed encrypted `CredentialService`
- Replaced in-memory conversation store with DB-backed `ConversationService` (conversations + messages persistence)
- Updated provider/Tavily services to read/write credentials via DB sessions
- Updated routes to use DB sessions (`providers`, `settings`, `conversations`, `chat`)
- Chat route now:
  - validates provider/Tavily configuration
  - creates/loads conversation
  - persists user message
  - loads recent history from DB
  - streams agent response via SSE
  - persists assistant message + metadata (sources/tool usage)
- Conversation endpoints now operate on PostgreSQL records (real persistence)

## Tests executed and results
### Automated tests
Command:
```bash
cd backend
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat_test \
CREDENTIAL_ENCRYPTION_KEY=<fernet-key> \
pytest -q
```
Result:
- **23 passed**

### Migration check
Command:
```bash
cd backend
alembic upgrade head
```
Result:
- Success (`0001_initial_phase3` applied)

### Notes on test environment
- Tests were run against a local PostgreSQL+pgvector instance (Docker `pgvector/pgvector:pg16`).
- A dedicated test database (`aurora_chat_test`) was used.
- External LLM/Tavily/embedding API calls are mocked in tests.

## Known limitations
- No full authentication/user management (workspace scoping still uses `X-Workspace-Id`, by design)
- Embedding dimension is fixed to 1536 in the migration/model; changing embedding model dimension requires a migration strategy
- Memory deduplication is basic (exact-content match per workspace)
- Conversation/message APIs return persisted records; frontend-backend integration is still pending (Phase 4)
- Real semantic memory requires embedding provider credentials/config to be set
- Docker was not available to run a fresh compose stack in this session's final state check after cleanup; migration/tests were already verified against a local pgvector container earlier

## Exact commands to run database and backend locally
From repo root:
```bash
docker compose up -d postgres
```

Create `.env` in `backend/` (from `.env.example`) and set at least:
```env
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat
CREDENTIAL_ENCRYPTION_KEY=<generate-fernet-key>
DEFAULT_EMBEDDING_PROVIDER=openai
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
```

Generate Fernet key:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Run migrations and start backend:
```bash
cd backend
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Create test DB (once) and run tests:
```bash
docker exec aurora-postgres psql -U aurora -d postgres -c "CREATE DATABASE aurora_chat_test;"
cd backend
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat_test \
CREDENTIAL_ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())") \
pytest -q
```
