# Aurora Chat Backend (Phase 2 + Phase 3)

FastAPI + LangChain backend for Aurora Chat.

## What’s implemented
- Multi-provider LLM integration (OpenAI, Gemini, Anthropic, OpenRouter) via LangChain
- Provider key validation and model discovery (real provider APIs)
- Tavily web search service + `web_search` agent tool (real Tavily API)
- Single LangChain tool-calling agent (`retrieve_memory`, `store_memory`, `web_search`)
- SSE streaming chat endpoint (`/api/v1/chat/stream`)
- PostgreSQL + pgvector persistence (Phase 3)
- Conversation/message persistence
- Workspace-scoped encrypted credential storage (Fernet)
- Semantic memory storage/retrieval with pgvector (cosine distance)

## Prerequisites
- Python 3.12+
- PostgreSQL with pgvector (or Docker)

## Start PostgreSQL + pgvector (Docker)
From repo root:
```bash
docker compose up -d postgres
```
This starts Postgres on `localhost:5433` with db/user/password `aurora/aurora/aurora_chat`.

## Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Generate a credential encryption key and set `CREDENTIAL_ENCRYPTION_KEY` in `.env`:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Configure embedding (required for memory tools):
```env
DEFAULT_EMBEDDING_PROVIDER=openai   # or gemini
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
```
Notes:
- Embedding provider/model is independent from chat provider selection.
- The embedding provider must have a configured API key in workspace settings (same provider key).
- `EMBEDDING_DIMENSIONS` must match the model and the DB vector column (migration default: 1536).

## Run migrations
```bash
cd backend
alembic upgrade head
```

## Run backend
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

API docs: `http://localhost:8000/docs`

## Key endpoints
- `GET /api/v1/health`
- `GET /api/v1/providers`
- `POST /api/v1/providers/{provider}/validate`
- `POST /api/v1/providers/{provider}/configure`
- `GET /api/v1/providers/{provider}/models`
- `GET /api/v1/settings/tavily`
- `POST /api/v1/settings/tavily/validate`
- `POST /api/v1/settings/tavily/configure`
- `POST /api/v1/chat/stream` (SSE)
- `POST/GET/GET(id)/DELETE(id) /api/v1/conversations`

## Tests
Integration tests use PostgreSQL+pgvector (test DB). With the docker postgres running:
```bash
docker exec aurora-postgres psql -U aurora -d postgres -c "CREATE DATABASE aurora_chat_test;"  # once
cd backend
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat_test \
CREDENTIAL_ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())") \
pytest -q
```

## Notes
- API keys are encrypted at rest (Fernet) and never returned by API responses.
- Workspace scoping uses `X-Workspace-Id` header (defaults to `local-workspace`).
- Memory is stored only when the agent calls `store_memory` (no auto-embedding of every message).
