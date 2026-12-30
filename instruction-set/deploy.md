
# Infrastructure & Deployment Design — Student Academic Assistant

## 1. Overview

The application will use free-tier cloud services wherever possible to minimise deployment costs.

The deployment architecture consists of:

1. Public Student Portal.
2. FastAPI Backend.
3. PostgreSQL Database with pgvector.
4. Redis Caching Service.
5. Google Gemini API.
6. Private Admin Portal and Backend.

The deployment is intended for a college assignment demonstration rather than a production-scale enterprise environment.

---

## 2. Deployment Technology Stack

| Component | Service |
|---|---|
| Student Portal | Vercel |
| Backend | Render |
| Database | Neon PostgreSQL |
| Vector Database | PostgreSQL + pgvector |
| Caching | Upstash Redis |
| AI Provider | Google Gemini API |
| Admin Portal | Local / Private Deployment |
| Source Code | GitHub |

Free-tier services will be used wherever available.

---

## 3. Student Portal Deployment

**Platform:** Vercel

The Next.js Student Portal will be deployed through Vercel.

Features:

- Hosting of the public student-facing frontend.
- Automatic deployment from GitHub.
- HTTPS support.
- Environment variable configuration.
- Frontend access to the FastAPI backend through authenticated APIs.

The Student Portal will be publicly accessible, but academic information will only be available to authenticated students.

---

## 4. Backend Deployment

**Platform:** Render

The FastAPI backend will be deployed using Render's free instance.

Responsibilities:

- Student authentication.
- Student academic information APIs.
- Attendance and assignment services.
- Syllabus retrieval.
- AI agent and Gemini integration.
- Conversation management.
- Redis caching.
- PostgreSQL communication.

### Free-Tier Considerations

Render's free instance may spin down after inactivity.

Consequently:

- The first request after inactivity may experience a cold start.
- Subsequent requests should be faster while the service remains active.
- Occasional startup delays are acceptable for the assignment demonstration.

The backend will use environment variables for configuration and secrets.

---

## 5. Database Deployment

**Platform:** Neon PostgreSQL

PostgreSQL will be hosted using Neon's free tier.

The database will contain the previously designed tables:

- Students and user credentials.
- Branches, academic years and semesters.
- Subjects and student-subject mappings.
- Attendance.
- Assignments and student assignments.
- Conversations and messages.
- Persistent memories.
- Admins and audit logs.
- Password reset requests.
- Syllabus documents and document chunks.

### Vector Database

The pgvector extension will be enabled within PostgreSQL.

It will store syllabus document embeddings and support semantic similarity searches.

PostgreSQL remains the primary source of truth for the application.

---

## 6. Redis Deployment

**Platform:** Upstash Redis

Redis will be hosted through Upstash's free tier.

Responsibilities:

- Student profile caching.
- Academic information caching.
- Attendance caching.
- Assignment caching.
- Syllabus retrieval result caching.

The previously designed Cache-Aside strategy will be maintained.

Redis will remain a temporary caching layer and will not replace PostgreSQL.

---

## 7. AI Provider Integration

**Provider:** Google Gemini API

The FastAPI backend will communicate with Gemini through the `google-genai` SDK.

Responsibilities:

- Student query understanding.
- Agent tool calling.
- Academic response generation.
- Syllabus question answering using retrieved context.
- Conversational responses.

The Gemini API key will remain exclusively on the backend.

It will be configured through environment variables and never exposed to the frontend or committed to GitHub.

---

## 8. Private Admin Portal Deployment

The Admin Portal will remain separate from the public Student Portal.

For the assignment demonstration:

- Admin Portal will run locally on the administrator's machine.
- Its administrative backend will remain private.
- Administrative operations will communicate with the database through restricted backend access.
- SSH key-based access and private connectivity will be used where applicable.
- No public administrative routes or public admin login page will be exposed.

The private administrative backend will support:

- Student record management.
- Subject management.
- Attendance updates.
- Assignment announcements.
- Syllabus document ingestion.
- Password-reset request management.
- Audit logging.

The Admin Portal will update the same academic database used by the Student Portal.

---

## 9. Networking and Security

### Public Components

- Student Portal hosted on Vercel.
- Student-facing FastAPI endpoints hosted on Render.

### Private Components

- Admin Portal.
- Administrative backend.
- Privileged database operations.

### Security Measures

1. HTTPS for public communication.
2. JWT authentication through HttpOnly and Secure cookies.
3. CORS restricted to the actual Student Portal origin.
4. Student identity derived from verified authentication tokens.
5. PostgreSQL and Redis credentials stored securely.
6. Database access restricted to trusted services.
7. Administrative operations restricted to private access.
8. Gemini API credentials kept on the backend.
9. No secrets committed to GitHub.

---

## 10. Environment and Secret Management

Environment variables will be used to configure the application.

### Backend Environment Variables

```env
DATABASE_URL=
REDIS_URL=
GEMINI_API_KEY=
JWT_SECRET_KEY=
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

### Frontend Environment Variables

```env
NEXT_PUBLIC_API_BASE_URL=
NEXT_PUBLIC_ADMIN_API_URL=
```

The following practices will be followed:

- Actual `.env` files will be excluded through `.gitignore`.
- `.env.example` will contain placeholder values.
- Production secrets will be configured through the respective hosting platforms.
- Sensitive credentials will never be included in frontend environment variables.

---

## 11. Deployment Workflow

GitHub will be used for source-code management and deployment integration.

### Student Portal

1. Developer pushes frontend changes to GitHub.
2. Vercel detects the changes.
3. Vercel builds the Next.js application.
4. Updated frontend is deployed.

### Backend

1. Developer pushes backend changes to GitHub.
2. Render detects the changes.
3. Render installs dependencies.
4. Render builds and starts the FastAPI application.
5. Backend becomes available through its deployed endpoint.

### Database

1. Database schema changes are defined through Alembic migrations.
2. Migrations are applied to the Neon PostgreSQL database.
3. Backend services use the updated schema.

### Admin Portal

The private Admin Portal and backend are started locally by the administrator.

---

## 12. Free-Tier Limitations

The application is designed for demonstration purposes.

Potential limitations include:

- Render cold starts after inactivity.
- Free-tier resource and usage limits.
- Gemini API rate limits and model-specific quotas.
- Database storage and compute limits.
- Redis command and storage limits.
- Dependence on third-party service availability.

These limitations are acceptable for the intended assignment demonstration.

The application will be tested against the actual free-tier limits before the final demonstration.

---

## 13. Backup and Recovery

- Database backups and exports will be maintained where supported by the selected free-tier plan.
- Database schema migrations will be maintained through Alembic.
- Source code will be maintained in GitHub.
- Environment secrets will be stored separately from source code.
- Database recovery procedures will be documented.

---

## 14. Final Infrastructure and Deployment Decisions

1. Free-tier services will be prioritised.
2. Vercel will host the Student Portal.
3. Render will host the FastAPI backend.
4. Neon will host PostgreSQL.
5. pgvector will operate within PostgreSQL.
6. Upstash will provide Redis caching.
7. Google Gemini API will provide AI capabilities.
8. The Admin Portal will remain privately deployed.
9. GitHub will manage source code and deployment integration.
10. Alembic will manage database migrations.
11. Environment variables will manage application configuration and secrets.
12. HTTPS and authenticated APIs will protect public communication.
13. Render cold starts will be accepted for the assignment demonstration.
14. The architecture will avoid unnecessary paid infrastructure.

---

## 15. Complete Deployment Architecture

```mermaid
flowchart TB
    A["Student Browser"] --> B["Vercel — Student Portal"]
    B --> C["Render — FastAPI Backend"]

    C --> D[("Neon PostgreSQL + pgvector")]
    C --> E[("Upstash Redis")]
    C --> F["Google Gemini API"]

    G["Administrator's Local Machine"] --> H["Private Admin Portal"]
    H --> I["Private Admin Backend"]

    I --> D
    I --> E

    J["GitHub Repository"] --> B
    J --> C
```
