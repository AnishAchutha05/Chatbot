
# Caching Design — Student Academic Assistant

## 1. Overview

Redis will be used as a temporary caching layer to improve response times and reduce repeated database queries.

PostgreSQL remains the primary source of truth. Redis will only store temporary copies of frequently requested data.

The caching architecture will follow the **Cache-Aside (Lazy Loading)** strategy.

---

## 2. Technology Stack

| Component | Technology |
|---|---|
| Caching System | Redis |
| Backend | FastAPI |
| Redis Client | redis-py |
| Primary Database | PostgreSQL |
| Vector Database | PostgreSQL + pgvector |

---

## 3. Cache-Aside Strategy

The backend checks Redis before querying PostgreSQL.

### Cache Workflow

1. Student sends a request.
2. Backend checks Redis for the requested data.
3. If the data exists, Redis returns the cached result.
4. If the data does not exist, the backend queries PostgreSQL or pgvector.
5. The retrieved result is stored in Redis with a configured TTL.
6. The backend returns the result to the student.

### Architecture

```mermaid
flowchart TD
    A["Student Request"] --> B["Backend Service"]
    B --> C{"Redis Cache Hit?"}
    C -->|Yes| D["Return Cached Data"]
    C -->|No| E["Fetch from PostgreSQL / pgvector"]
    E --> F["Store in Redis with TTL"]
    F --> G["Return Data"]
```

---

## 4. Data to Be Cached

Redis will cache frequently requested information:

| Data | Cache Key |
|---|---|
| Student Profile | `student:{id}:profile` |
| Student Academic Details | `student:{id}:academic` |
| Overall Attendance | `student:{id}:attendance` |
| Subject Attendance | `student:{id}:attendance:{subject_id}` |
| Upcoming Assignments | `student:{id}:assignments:upcoming` |
| Missed Assignments | `student:{id}:assignments:missed` |
| Completed Assignments | `student:{id}:assignments:completed` |
| Syllabus Retrieval Results | `syllabus:{subject_code}:query:{hash}` |

Cache keys containing student information will always be scoped to the authenticated student's ID.

---

## 5. Time-to-Live (TTL)

Each cached entry will have a configured expiration time.

TTL values will be finalized during implementation and testing.

When an entry expires, Redis automatically removes it. The next request retrieves fresh information from the primary database and repopulates the cache.

---

## 6. Cache Invalidation

Cached data must be invalidated whenever its corresponding academic information is updated.

Examples:

- Student profile update → invalidate student profile cache.
- Attendance update → invalidate overall and affected subject attendance caches.
- Assignment update → invalidate affected assignment caches.
- Syllabus update → invalidate related syllabus retrieval cache entries.

After an update, the next request fetches the latest information from PostgreSQL or pgvector.

Cache invalidation will be handled by the relevant backend services.

---

## 7. Error Handling

| Situation | Expected Behaviour |
|---|---|
| Cache hit | Return cached information |
| Cache miss | Fetch from the primary database |
| Redis unavailable | Continue using PostgreSQL or pgvector |
| Cache entry expired | Retrieve fresh information |
| Stale cache detected | Invalidate and refresh the entry |
| Database unavailable | Return a controlled error |

Redis failure must not make the academic information system unusable when PostgreSQL is available.

---

## 8. Security and Access Control

1. Redis will not be exposed publicly.
2. Only trusted backend services can access Redis.
3. Student-specific cache keys will include the authenticated student ID.
4. Cache entries will not be used to bypass student authorization.
5. Sensitive authentication credentials and passwords will not be cached.
6. Redis will not store permanent academic records or conversation history.

---

## 9. Final Caching Design Decisions

1. Redis will be used as the temporary caching layer.
2. PostgreSQL remains the primary source of truth.
3. Cache-Aside (Lazy Loading) will be used.
4. Frequently requested student academic information will be cached.
5. Frequently requested syllabus retrieval results will be cached.
6. Cache keys will be scoped to the relevant student or subject.
7. Cached entries will use configurable TTL values.
8. Backend services will handle cache invalidation after updates.
9. Redis failure will fall back to direct database access.
10. Conversation history and permanent academic information will remain in PostgreSQL.
11. AI-generated chatbot responses will not be cached initially.

---

## 10. Complete Caching Architecture

```mermaid
flowchart TB
    A["Student Request"] --> B["FastAPI Backend"]
    B --> C["Relevant Backend Service"]
    C --> D{"Check Redis"}

    D -->|Cache Hit| E["Return Cached Data"]
    D -->|Cache Miss| F["Query PostgreSQL / pgvector"]

    F --> G["Retrieve Data"]
    G --> H["Store Result in Redis with TTL"]
    H --> I["Return Data"]

    J["Admin Update"] --> K["Private Admin Backend"]
    K --> L["Update PostgreSQL"]
    L --> M["Invalidate Affected Redis Keys"]
```
