# ExamAssist — Student Academic Information & Study Assistant

ExamAssist is a full-stack AI study assistant for school students. It combines a chat UI, a FastAPI + LangChain backend, PostgreSQL + pgvector, and Gemini-powered RAG retrieval to answer academic questions with clear, student-friendly explanations.

It is designed as a **localhost project** (no cloud deployment required) and uses a curated academic Q&A knowledge base (100 simulated educational FAQs across 10 subjects) for grounded retrieval.

> **Note:** The included academic content is *simulated educational content* for learning/demo purposes. It is **not** official CBSE/ICSE/board material and should not be treated as an official answer key.

---

## What ExamAssist can do

- **Academic Q&A chat assistant** for 10 school subjects:
  - Mathematics, Physics, Chemistry, Biology, English, History, Geography, Civics, Economics, Computer Science
- **Concept explanations** in simple language
- **Step-by-step problem solving** (math/physics style questions)
- **Definitions, examples, revision notes, summaries, and practice help**
- **Follow-up questions** using conversation history
- **RAG (Retrieval-Augmented Generation)** over an academic FAQ knowledge base:
  - HF/local embeddings (`sentence-transformers/all-MiniLM-L6-v2`, 384 dims) for FAQ retrieval
  - PostgreSQL + pgvector similarity search
  - Retrieved sources shown in the UI
- **Real-time streaming responses** (SSE)
- **Conversation persistence** (saved in PostgreSQL)
- **Provider settings UI** (configure your own API keys)
  - **Chat providers supported:** OpenAI, Google Gemini, Anthropic (Claude), OpenRouter
  - **Embeddings (RAG retrieval) in this setup:** Hugging Face `sentence-transformers/all-MiniLM-L6-v2` (384 dims) via `HF_TOKEN` (or local sentence-transformers if installed). Gemini is used for chat only.
- **Optional web search** (Tavily) via toggle (for general/current info when enabled)
- **Memory tools** (existing agent tools) kept separate from academic FAQ knowledge

---

## Architecture (high level)

**Frontend (Next.js/React/TS/Tailwind)**
→ **Backend (FastAPI + LangChain single agent, SSE)**
→ **HF/local MiniLM embeddings + pgvector retrieval** (`exam_faqs`)
→ **Chat model response** (Gemini/OpenAI/Anthropic/OpenRouter)
→ **Frontend streaming UI**

### Main components
- `frontend/` — Next.js app (chat UI, settings modal, streaming)
- `backend/` — FastAPI app (API, agent, tools, services, DB models, migrations)
- `backend/data/academic_faqs.json` — 100 simulated academic Q&A records (10 per subject)
- `backend/scripts/seed_academic_faqs.py` — seed/validate script (idempotent upsert)

---

## Requirements

### System requirements
- **Python** 3.12+ (3.11 may work, project tested with 3.12)
- **Node.js** 18+ (recommended 20+)
- **npm**
- **Docker + Docker Compose** (for PostgreSQL + pgvector)

### API keys (bring your own)
- **Google Gemini API key** (recommended for chat in this setup)
  - Used for **chat generation** (Gemini provider)
- **Hugging Face token** (`HF_TOKEN`) (required for default embedding setup)
  - Used for embeddings (`sentence-transformers/all-MiniLM-L6-v2`) to seed/search the academic FAQ knowledge base
  - Put it in `backend/.env` as `HF_TOKEN=...` (do not commit it)
- **Tavily API key** (optional, only if you want web search)

### Important: no keys are included
- This repo does **not** include anyone’s API keys.
- `.env` files are ignored by git.
- When you clone the project, you configure **your own** keys in the app Settings (or local env).

---

## Project data (academic knowledge base)

The project includes a curated dataset:
- File: `backend/data/academic_faqs.json`
- Total: **100 Q&A records**
- Coverage: **10 subjects × 10 questions**

Each record includes:
`id, question, answer, subject, category, topic, difficulty, grade_level, keywords, explanation, example, content_type, source_type, source, is_active`

The seeding script validates:
- exactly 100 records
- exactly 10 per subject
- required fields present

---

## Quick start (local)

### 1) Clone and start PostgreSQL (pgvector)
```bash
git clone <your-repo-url>
cd chatbot

docker compose up -d postgres
```

This starts Postgres+pgvector on `localhost:5433` (db/user/password: `aurora_chat / aurora / aurora`).

### 2) Backend setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` (minimum):
```env
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat
CREDENTIAL_ENCRYPTION_KEY=<generate-a-fernet-key>

# Embeddings (Hugging Face Inference API; keeps embeddings off Gemini free tier)
DEFAULT_EMBEDDING_PROVIDER=local
DEFAULT_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSIONS=384
HF_TOKEN=your_hf_token_here
```

Generate a Fernet key:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Run migrations:
```bash
alembic upgrade head
```

Start backend:
```bash
uvicorn app.main:app --reload --port 8000
```

Backend:
- API: `http://localhost:8000`
- Docs: `http://localhost:8000/docs`

### 3) Frontend setup
Open a new terminal:
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Frontend:
- App: `http://localhost:3000`

`frontend/.env.local` (default):
```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_WORKSPACE_ID=local-workspace
```

---

## Configure your API key (required)

1. Open `http://localhost:3000`
2. Go to **Settings**
3. Add and validate your **Gemini API key** (for chat)
4. Select a Gemini chat model
5. Ensure `HF_TOKEN` is set in `backend/.env` (for embeddings)

### Recommended Gemini chat model (for tool-calling in this setup)
- `gemini-2.5-flash-lite` (verified for tool-calling/RAG in this project setup)

> You can try other Gemini models, but some models/SDK combinations may have tool-calling compatibility issues.

---

## Automatic FAQ seeding (on startup)

The backend includes an **auto-seed on startup** check:
- If `exam_faqs` is empty, the app will auto-seed `backend/data/academic_faqs.json` on startup (requires valid embedding config, e.g. `HF_TOKEN`).
- If embedding config is missing/invalid, startup will skip seeding and log a warning (the app still starts).

### Manual seed (recommended / explicit)
After setting `HF_TOKEN` in `backend/.env` (and restarting backend if needed):
```bash
cd backend
source .venv/bin/activate
python scripts/seed_academic_faqs.py --workspace-id local-workspace --file data/academic_faqs.json
```

Dry-run validation only (no embeddings/DB writes):
```bash
python scripts/seed_academic_faqs.py --dry-run
```

### Verify seeded data
```bash
docker exec -it aurora-postgres psql -U aurora -d aurora_chat -c "select count(*) from exam_faqs;"
docker exec -it aurora-postgres psql -U aurora -d aurora_chat -c "select subject, count(*) from exam_faqs group by subject order by subject;"
```

Expected:
- total = 100
- 10 rows per subject

---

## How to use

1. Start DB, backend, frontend
2. Configure Gemini key in Settings (chat) and set `HF_TOKEN` in `backend/.env` (embeddings)
3. Pick a subject or use a suggested prompt
4. Ask a question (e.g. “Explain photosynthesis”, “Solve 2x + 3 = 7 step by step”)
5. Watch the response stream; sources from the academic knowledge base may appear under the answer

### Web search (optional)
- Configure Tavily key in Settings
- Toggle **Web Search** in chat input
- Use for general/current info; academic FAQ knowledge remains the primary source for study questions

---

## Environment variables

### Backend (`backend/.env`)
See `backend/.env.example` for the full list.

Common values:
```env
APP_NAME=Aurora Chat
API_V1_PREFIX=/api/v1
FRONTEND_ORIGIN=http://localhost:3000

DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat
DATABASE_ECHO=false

CREDENTIAL_ENCRYPTION_KEY=...

DEFAULT_EMBEDDING_PROVIDER=local
DEFAULT_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSIONS=384

MEMORY_TOP_K=5
MEMORY_SIMILARITY_THRESHOLD=0.45
```

### Frontend (`frontend/.env.local`)
```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_WORKSPACE_ID=local-workspace
```

---

## Testing

### Backend tests
```bash
cd backend
source .venv/bin/activate
pytest -q
```

### Frontend tests / lint / build
```bash
cd frontend
npm test
npm run lint
npm run build
```

---

## Troubleshooting

- **Docker permission denied**: add your user to `docker` group or run with appropriate permissions.
- **No answers / retrieval not working**: ensure Gemini chat key is configured, `HF_TOKEN` is set for embeddings, and academic FAQs are seeded.
- **Embedding/seed fails**: confirm `HF_TOKEN` is valid, embedding model/dimensions match (`384` for MiniLM-L6-v2), and `CREDENTIAL_ENCRYPTION_KEY` is set.
- **Model/tool-call error**: try `gemini-2.5-flash-lite`.
- **CORS issues**: confirm `FRONTEND_ORIGIN` in backend `.env` matches frontend URL.

---

## Security & privacy notes

- No API keys are committed to this repository.
- Provider/Tavily keys are stored encrypted in the database (Fernet) and are not returned by API responses.
- Do not commit `.env` files.

---

## Project status / docs

Additional reports in repo:
- `PROJECT_ACADEMIC_ASSISTANT_REPORT.md`
- `PROJECT_DIRECTION_CHANGE_REPORT.md`
- `PHASE4_REPORT.md`
- `PHASE5_REPORT.md`
