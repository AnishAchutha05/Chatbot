# PROJECT ACADEMIC ASSISTANT REPORT — ExamAssist

## 1. Project overview
ExamAssist is a Student Academic Information and Study Assistant (localhost) built on the existing Next.js + FastAPI + LangChain + PostgreSQL/pgvector architecture. It retrieves curated academic Q&A content using Gemini-hosted embeddings + pgvector, then uses Gemini chat generation to explain answers in a student-friendly way.

## 2. Problem statement
Students need quick, clear explanations for school subjects, step-by-step problem solving, and revision help. ExamAssist provides a local web app that retrieves relevant academic content from a vector database and uses an LLM to explain answers naturally.

## 3. Target users
School students (general school level) across 10 subjects.

## 4. System architecture
Student question (frontend) → FastAPI `/api/v1/chat/stream` (SSE) → LangChain single agent → `search_academic_faqs` tool → Gemini query embedding (`gemini-embedding-001`, 1536 dims) → PostgreSQL/pgvector similarity search (`exam_faqs`) → retrieved FAQ context → Gemini chat model → streamed SSE response → frontend (answer + academic sources).

## 5. Technologies used
- Frontend: Next.js 15, React 19, TypeScript, Tailwind CSS
- Backend: FastAPI, LangChain, SSE
- DB: PostgreSQL + pgvector, SQLAlchemy 2.x async, Alembic
- Embeddings: **Google Gemini hosted embeddings** (`gemini-embedding-001`, `output_dimensionality=1536`)
- Chat LLM: Gemini via existing provider integration (same Gemini API credential)

## 6. Ten supported subjects
Mathematics, Physics, Chemistry, Biology, English, History, Geography, Civics, Economics, Computer Science (10 records each).

## 7. Dataset structure and sample questions
Dataset: `backend/data/academic_faqs.json` (100 records, 10/subject).
Fields: `id, question, answer, subject, category, topic, difficulty, grade_level, keywords, explanation, example, content_type, source_type, source, is_active`.
Content is simulated educational content (not official board material).

## 8. Knowledge retrieval process
- Query embedding via Gemini `gemini-embedding-001` (`RETRIEVAL_QUERY`, 1536 dims).
- Document embeddings via same model (`RETRIEVAL_DOCUMENT`, 1536 dims) during seeding.
- pgvector cosine-distance search over `exam_faqs` (active records), with subject filtering and top-k.
- Similarity threshold + lightweight keyword-overlap fallback.
- Returns question/answer/explanation/example/subject/topic/difficulty/source metadata.

## 9. Agent workflow
- Single LangChain tool-calling agent.
- Primary tool: `search_academic_faqs(question, subject)`.
- Uses retrieved academic content as primary reference; explains naturally; does not claim official board material.
- Existing memory/web-search/provider integrations preserved.

## 10. Testing results
### Backend (real PostgreSQL+pgvector test DB)
Command:
```bash
cd backend
DATABASE_URL=postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat_test \
CREDENTIAL_ENCRYPTION_KEY=<fernet-key> \
pytest -q
```
Result: **34 passed**.

### Frontend
- `npm run lint`: **pass**
- `npm test`: **6 passed**
- `npm run build`: **pass**

## 11. Limitations
- Simulated educational content only (not official board/CBSE/ICSE material).
- Gemini tool-calling compatibility depends on selected Gemini chat model/version. In this environment, `gemini-2.5-flash-lite` verified for E2E tool-calling; `gemini-2.5-flash` hit a `thought_signature` tool-call error with current `langchain-google-genai`.
- Retrieval can return low-relevance matches for out-of-dataset questions; agent prompt instructs honesty/limitation handling.

## 12. Responsible AI and educational-content limitations
- Not official syllabus/exam answer key.
- Agent instructed not to invent facts/formulas and to be transparent about uncertainty.
- Students should verify important answers with teachers/textbooks/official sources.

## 13. Instructions to run locally
```bash
# DB
docker compose up -d postgres

# Backend
cd backend
cp .env.example .env
# set DATABASE_URL, CREDENTIAL_ENCRYPTION_KEY, DEFAULT_EMBEDDING_PROVIDER=gemini,
# DEFAULT_EMBEDDING_MODEL=gemini-embedding-001, EMBEDDING_DIMENSIONS=1536
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Configure Gemini API key in app Settings (workspace local-workspace)
# (used for both Gemini chat and Gemini embeddings)

# Seed academic FAQs (real Gemini embeddings)
cd backend
python scripts/seed_academic_faqs.py --workspace-id local-workspace --file data/academic_faqs.json

# Frontend
cd frontend
cp .env.example .env.local
npm install
npm run dev
```
