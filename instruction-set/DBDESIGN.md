
# Database Design — Student Academic Assistant

## 1. PostgreSQL — Primary Database

PostgreSQL stores all permanent application information.

### A. Student and Identity Management

| Table | Columns |
|---|---|
| `branches` | `id` (PK), `name`, `code` |
| `academic_years` | `id` (PK), `start_year`, `end_year` |
| `semesters` | `id` (PK), `semester_number`, `academic_year_id` (FK) |
| `students` | `id` (PK), `usn` (unique), `name`, `serial_number`, `branch_id` (FK), `semester_id` (FK) |
| `user_credentials` | `id` (PK), `student_id` (FK, unique), `password_hash`, `account_status` |

**Relationships:**
- One branch has many students.
- One academic year has many semesters.
- One semester has many students.
- One student has one user credential.

### B. Academic Information

| Table | Columns |
|---|---|
| `subjects` | `id` (PK), `subject_code` (unique), `subject_name`, `semester_id` (FK) |
| `student_subjects` | `id` (PK), `student_id` (FK), `subject_id` (FK) |
| `attendance` | `id` (PK), `student_subject_id` (FK), `attended_classes`, `total_classes`, `updated_at` |
| `assignments` | `id` (PK), `subject_id` (FK), `title`, `description`, `deadline`, `announced_at` |
| `student_assignments` | `id` (PK), `assignment_id` (FK), `student_id` (FK), `status`, `submitted_at` |

**Relationships:**
- Students and subjects have a many-to-many relationship through `student_subjects`.
- Each student-subject enrolment has one attendance record.
- One subject has many assignments.
- Assignments and students have a many-to-many relationship through `student_assignments`.

**Assignment status:**
- `upcoming`
- `completed`
- `missed`

Upcoming and missed statuses can be derived from the deadline and submission state.

### C. AI and Conversation Management

| Table | Columns |
|---|---|
| `conversations` | `id` (PK), `student_id` (FK), `title`, `created_at` |
| `messages` | `id` (PK), `conversation_id` (FK), `role`, `content`, `created_at` |
| `memories` | `id` (PK), `student_id` (FK), `content`, `updated_at` |

**Relationships:**
- One student has many conversations.
- One conversation has many messages.
- One student has many memories.

Conversation history is stored in PostgreSQL, not Redis.

### D. Administration and Auditing

| Table | Columns |
|---|---|
| `admins` | `id` (PK), `username`, `password_hash` |
| `audit_logs` | `id` (PK), `admin_id` (FK), `action`, `entity_type`, `entity_id`, `timestamp` |
| `password_reset_requests` | `id` (PK), `student_id` (FK), `status`, `requested_at`, `resolved_at`, `resolved_by` (FK to admins) |

**Password Reset Request Status:**
- `pending`
- `completed`
- `rejected`

**Password Reset Request Workflow:**
1. Student submits a password-reset request.
2. Backend creates a request in PostgreSQL with `pending` status.
3. Admin Panel displays the pending request.
4. Administrator verifies the student's identity and resets the password.
5. Request status is updated to `completed`.
6. If the request is rejected, its status is updated to `rejected`.

The table stores request metadata only. Passwords must never be stored in this table.

The admin panel updates existing academic tables rather than maintaining separate academic records.

---

## 2. PostgreSQL + pgvector — RAG Storage

The pgvector extension will run inside the same PostgreSQL instance.

### A. `syllabus_documents`

Tracks syllabus documents and their versions.

| Column | Purpose |
|---|---|
| `id` | Primary key |
| `subject_id` | FK to `subjects` |
| `academic_year_id` | FK to `academic_years` |
| `version` | Syllabus version identifier |
| `is_active` | Indicates whether this is the currently applicable syllabus |
| `created_at` | Record creation timestamp |
| `updated_at` | Last update timestamp |

**Relationships:**
- One subject can have multiple syllabus document versions.
- One academic year can have multiple syllabus documents.
- Each syllabus document belongs to one subject and academic year.
- One syllabus document has many document chunks.

### B. `document_chunks`

Stores the processed syllabus content and its vector embeddings.

| Column | Purpose |
|---|---|
| `id` | Primary key |
| `syllabus_document_id` | FK to `syllabus_documents` |
| `subject_id` | FK to `subjects` |
| `academic_year_id` | FK to `academic_years` |
| `chunk_content` | Extracted syllabus content |
| `embedding` | 384-dimensional vector |
| `metadata` | Module, unit and topic information |

**Relationships:**
- One syllabus document has many document chunks.
- One subject has many document chunks.
- One academic year has many document chunks.
- Each document chunk stores its corresponding embedding.

Syllabus identification uses subject codes such as `BCS503`, obtained through the subject relationship.

**Embedding model:** `sentence-transformers/all-MiniLM-L6-v2`.

The model generates 384-dimensional embeddings. Deployment memory and performance must be tested.

No separate embeddings table is required.

---

## 3. Redis — Caching Database

Redis is a temporary caching layer, not a source of truth.

### Proposed Cache Keys

| Cache key | Cached information |
|---|---|
| `student:{id}:profile` | Student profile |
| `student:{id}:attendance` | Overall attendance summary |
| `student:{id}:attendance:{subject_id}` | Subject-wise attendance |
| `student:{id}:assignments:upcoming` | Upcoming assignments |
| `student:{id}:assignments:missed` | Missed assignments |
| `student:{id}:assignments:completed` | Completed assignments |
| `syllabus:{subject_code}:query:{hash}` | Frequently requested syllabus retrieval results |

### Cache Behaviour

1. Backend checks Redis.
2. Cache hit: return cached information.
3. Cache miss: retrieve information from PostgreSQL or pgvector.
4. Store the result in Redis with an appropriate TTL.
5. Return the result.

Administrative updates must invalidate affected cache entries.

### Redis Will Not Store

- Conversation history.
- Permanent student records.
- Original syllabus content.
- Permanent assignment information.
- Authoritative attendance records.

---

## 4. Complete Database Architecture

### PostgreSQL
Permanent relational information:
- Students
- Branches
- Academic years
- Semesters
- Subjects
- Student-subject enrolments
- Attendance
- Assignments
- Student assignment status
- Conversations
- Messages
- Memories
- Admins
- Audit logs
- Password reset requests
- Syllabus document versions

### pgvector
Syllabus semantic retrieval:
- Syllabus documents
- Document chunks
- 384-dimensional embeddings
- Chunk metadata

### Redis
Temporary high-speed caching:
- Student profiles
- Attendance summaries
- Assignment lists
- Frequently requested syllabus retrieval results

---

## 5. Final Design Decisions

1. PostgreSQL is the single source of truth.
2. pgvector operates within PostgreSQL.
3. Redis is exclusively for temporary caching.
4. Conversation history stays in PostgreSQL.
5. Student records are isolated by authenticated student identity.
6. Syllabus is identified through subject codes, not filenames.
7. Syllabus document versions are tracked through `syllabus_documents`.
8. Assignment announcements are subject-specific, with individual completion tracking.
9. Upcoming and missed assignment states are derived from deadlines and submission state where appropriate.
10. Admin updates modify existing academic tables.
11. Cache invalidation follows administrative updates.
12. The Admin Panel is private and separate from the public Student Portal.
13. Password reset requests are stored in PostgreSQL and managed through the private Admin Panel.
