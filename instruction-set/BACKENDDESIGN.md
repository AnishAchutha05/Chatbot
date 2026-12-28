
# Backend Design — Student Academic Assistant

## 1. Backend Architecture

The backend will be developed using Python and FastAPI. It will handle API requests, authentication, academic information retrieval, AI integration, caching and database communication.

### Backend Architecture Flow

1. Student sends a request through the frontend.
2. FastAPI receives and validates the request.
3. Authentication and authorization verify the student's identity and permissions.
4. The appropriate service processes the request.
5. The service retrieves information from Redis or PostgreSQL.
6. For AI-related requests, the agent coordinates Gemini, backend tools and RAG retrieval.
7. The backend returns the response to the frontend.

### Core Backend Components

| Component | Responsibility |
|---|---|
| API Layer | Receives requests and returns responses |
| Authentication Layer | Student authentication and identity verification |
| Authorization Layer | Enforces student-level access restrictions |
| Service Layer | Handles academic business logic |
| AI & Agent Layer | Gemini integration and agent orchestration |
| Data Access Layer | Database queries and data retrieval |
| Caching Layer | Redis operations and cache invalidation |

---

## 2. Backend Module Structure

The backend will be organised into independent functional modules.

| Module | Responsibility |
|---|---|
| `auth` | Student authentication and JWT management |
| `students` | Student profile and academic details |
| `attendance` | Attendance retrieval and calculations |
| `assignments` | Assignment retrieval and status management |
| `subjects` | Subject information |
| `syllabus` | Syllabus retrieval and RAG integration |
| `chat` | Conversation and message management |
| `agent` | Gemini integration and tool orchestration |
| `admin` | Private academic data management |
| `cache` | Redis operations and cache invalidation |

The administrative module will run separately from the public student API deployment.

---

## 3. API Design

All public student APIs will use the `/api/v1` prefix.

### A. Authentication APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/login` | Student login |
| POST | `/api/v1/auth/logout` | Student logout |
| GET | `/api/v1/auth/me` | Retrieve authenticated student identity |

### B. Student APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/students/me` | Retrieve student profile |
| GET | `/api/v1/students/me/academic` | Retrieve branch, semester and academic details |

Student identity will be derived from the authenticated token. Students cannot specify another student's ID to retrieve their information.

### C. Attendance APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/attendance` | Retrieve overall attendance |
| GET | `/api/v1/attendance/{subject_code}` | Retrieve subject-wise attendance |

### D. Assignment APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/assignments` | Retrieve all student assignments |
| GET | `/api/v1/assignments/upcoming` | Retrieve upcoming assignments |
| GET | `/api/v1/assignments/missed` | Retrieve missed assignments |
| GET | `/api/v1/assignments/completed` | Retrieve completed assignments |
| GET | `/api/v1/assignments/{id}` | Retrieve assignment details |

### E. Syllabus APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/syllabus` | Retrieve available subjects and syllabus information |
| GET | `/api/v1/syllabus/{subject_code}` | Retrieve subject syllabus |
| POST | `/api/v1/syllabus/search` | Perform semantic syllabus search |

### F. Chat APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/chat` | Send a message and receive an AI response |
| GET | `/api/v1/chat/conversations` | Retrieve student's conversations |
| GET | `/api/v1/chat/conversations/{id}` | Retrieve conversation history |
| DELETE | `/api/v1/chat/conversations/{id}` | Delete a conversation |

### G. Private Admin APIs

These endpoints belong exclusively to the private Admin Panel backend and will not be included in the public API deployment.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/internal/students` | Register a student |
| PATCH | `/internal/students/{id}` | Update student information |
| PUT | `/internal/attendance/{id}` | Update attendance |
| POST | `/internal/assignments` | Announce an assignment |
| PATCH | `/internal/assignments/{id}` | Update an assignment |
| POST | `/internal/syllabus` | Add a syllabus version |
| PATCH | `/internal/syllabus/{id}` | Update a syllabus version |

Administrative requests must be authenticated and authorised independently of student authentication.

---

## 4. Backend Technology Stack

| Component | Technology |
|---|---|
| Framework | FastAPI |
| Programming Language | Python |
| ORM | SQLAlchemy 2.x |
| Database Driver | asyncpg |
| Data Validation | Pydantic |
| Database Migrations | Alembic |
| Authentication | JWT |
| Password Hashing | Argon2 |
| Cache Client | redis-py |
| AI SDK | google-genai |
| HTTP Client | HTTPX |

---

## 5. API Communication

The application will use REST APIs for communication between the frontend and backend.

REST provides a straightforward interface for retrieving academic information, managing student requests and interacting with the AI chatbot.

All public endpoints will use JSON for request and response payloads, except where streaming responses are used.

---

## 6. Chat Response Handling

The chatbot will support streaming responses.

When a student sends a message:

1. The backend receives the request.
2. The agent processes the query.
3. Required academic information is retrieved.
4. Gemini generates the response.
5. The response is streamed to the frontend.

Streaming will provide a more responsive conversational experience.

Server-Sent Events (SSE) can be used for streaming responses.

---

## 7. Agent Memory Management

Persistent conversational memory will be maintained using PostgreSQL.

The application will maintain:

- Conversation history.
- Individual student conversation sessions.
- Relevant persistent conversational memories.
- Context required for follow-up questions.

Redis will not be used for conversation history or persistent agent memory.

Memory will remain associated with the authenticated student.

---

## 8. Admin Backend Separation

The Admin Panel will operate through a separate private backend process.

The administrative backend will:

- Run independently from the public student backend.
- Remain inaccessible through public internet routes.
- Be started locally or accessed through secure private connectivity.
- Communicate with the production database through an encrypted SSH tunnel or private network.
- Manage student and academic information through controlled administrative operations.

The public student backend will not contain or expose administrative endpoints.

---

## 9. Backend Security Rules

1. Every student endpoint derives student identity from the authenticated token.
2. Students cannot retrieve another student's academic information.
3. Student IDs supplied by clients must never override authenticated identity.
4. The AI agent cannot execute arbitrary SQL queries.
5. AI tools interact with controlled backend services.
6. Redis operations are handled through the caching module.
7. PostgreSQL remains the source of truth.
8. Public and private administrative backends are deployed separately.
9. Administrative operations require independent authorisation.
10. Sensitive configuration and API keys are maintained through environment variables and secret management.

---

## 10. Final Backend Design Decisions

1. FastAPI will serve as the primary backend framework.
2. SQLAlchemy 2.x and asyncpg will handle database communication.
3. Pydantic will handle request and response validation.
4. REST APIs will be used for frontend-backend communication.
5. JWT will handle student authentication.
6. Gemini will be the only AI provider.
7. The agent will use controlled backend tools for academic information retrieval.
8. SSE will support streaming chatbot responses.
9. Persistent conversation memory will be maintained in PostgreSQL.
10. Redis will handle temporary caching.
11. The Admin Panel will use a separate private backend process.
12. Administrative endpoints will not exist in the public student deployment.
