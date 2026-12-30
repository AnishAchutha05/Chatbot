
# Integration & Testing Design — Student Academic Assistant

## 1. Overview

The purpose of integration and testing is to verify that the major components of the application work correctly together.

Testing will remain lightweight and focused on validating essential functionality before the assignment demonstration.

The objective is to identify and fix critical issues without introducing unnecessary testing complexity.

---

## 2. Integration Scope

The following components will be integrated:

| Component | Integration |
|---|---|
| Student Portal | FastAPI REST APIs |
| Admin Portal | Private administrative backend |
| FastAPI | PostgreSQL |
| FastAPI | Redis |
| AI Agent | Gemini API |
| AI Agent | Backend academic tools |
| RAG | PostgreSQL + pgvector |
| Backend | SSE chatbot streaming |

---

## 3. Authentication Testing

Verify that:

1. Students can log in using their USN and password.
2. Invalid credentials are rejected.
3. Authenticated sessions can access protected endpoints.
4. Unauthenticated requests are rejected.
5. Logout invalidates the active session appropriately.

---

## 4. Student Data Testing

Verify that:

1. Student profile information is retrieved correctly.
2. Attendance information belongs to the authenticated student.
3. Assignment information belongs to the authenticated student.
4. Student academic details are displayed correctly.
5. One student cannot access another student's information.

**Important:** Student identity must always be derived from the authenticated backend session.

---

## 5. Database and Redis Integration Testing

### PostgreSQL

Verify that:

- Student records can be retrieved.
- Attendance information is retrieved correctly.
- Assignment information is retrieved correctly.
- Conversations and messages are stored.
- Syllabus documents and chunks are stored correctly.

### Redis

Verify that:

- Cache misses retrieve information from PostgreSQL.
- Cache hits return cached information.
- Expired entries are refreshed.
- Academic updates invalidate affected cache entries.
- Redis unavailability does not prevent normal database access.

---

## 6. AI and Agent Testing

Verify that:

1. Gemini successfully generates chatbot responses.
2. The agent recognises common academic queries.
3. Appropriate backend tools are selected.
4. Tool results are incorporated into responses.
5. Conversation context is maintained.
6. Persistent memories can be retrieved when relevant.
7. Unsupported academic information is not fabricated.

### Example Queries

| Query | Expected Behaviour |
|---|---|
| What is my USN? | Retrieve student profile |
| What is my attendance? | Retrieve overall attendance |
| Show my attendance for BCS503 | Retrieve subject attendance |
| What assignments are pending? | Retrieve upcoming assignments |
| Explain Module 2 of BCS503 | Use syllabus RAG |
| What did we discuss earlier? | Use conversation context |

---

## 7. RAG Testing

### Document Ingestion

Verify that:

- A valid syllabus PDF can be uploaded.
- Document content is extracted.
- Chunks and embeddings are generated.
- Chunks and embeddings are stored in PostgreSQL + pgvector.
- Syllabus version information is maintained.

### Student Retrieval

Verify that:

- A syllabus-related question can be submitted.
- The relevant subject is identified.
- Relevant syllabus chunks are retrieved.
- Gemini receives the retrieved context.
- Generated answers are supported by the syllabus content.

---

## 8. Frontend Integration Testing

### Student Portal

Verify that:

- Student login works.
- Dashboard displays the correct student information.
- Attendance and assignments load correctly.
- Syllabus information is accessible.
- Chatbot messages are submitted successfully.
- Streaming responses display correctly.
- Conversation history can be accessed.
- Loading and error states are displayed appropriately.

### Admin Portal

Verify that:

- Academic records can be created and updated.
- Attendance updates are saved.
- Assignments can be announced and updated.
- Syllabus documents can be uploaded.
- Password-reset requests can be managed.
- Administrative actions are recorded.

---

## 9. Essential End-to-End Scenarios

Only a small number of complete workflows will be tested.

| Scenario | Expected Result |
|---|---|
| Student login | Correct student session created |
| View academic information | Correct student data displayed |
| Ask attendance question | Correct attendance returned |
| Ask assignment question | Correct assignment information returned |
| Ask syllabus question | Relevant syllabus-based answer generated |
| Update attendance through Admin Portal | Student sees updated information |
| Two students log in separately | Their information remains isolated |

---

## 10. Error Handling Verification

Verify controlled behaviour for:

- Invalid login credentials.
- Expired authentication sessions.
- Missing academic information.
- Unknown subjects.
- Redis unavailability.
- Database connection failure.
- Gemini API failure.
- Invalid syllabus documents.
- No relevant syllabus chunks found.

The application should display understandable error messages without exposing internal technical details.

---

## 11. Testing Approach

Testing will be limited to the following:

1. **Focused unit tests:** Verify important backend functions and calculations.
2. **Basic API tests:** Verify critical endpoints and authentication.
3. **Integration checks:** Verify communication between major components.
4. **Manual end-to-end tests:** Verify essential student and administrator workflows.

No extensive automated testing framework or unnecessary performance testing will be introduced.

---

## 12. Final Integration & Testing Decisions

1. Testing will focus on essential application functionality.
2. Authentication and student data isolation are critical.
3. PostgreSQL and Redis integration will be verified.
4. Gemini API and agent tool execution will be tested.
5. RAG ingestion and retrieval will be verified.
6. Student and Admin Portal integration will be checked.
7. A limited number of end-to-end scenarios will be performed.
8. Critical errors will be fixed before demonstration.
9. Excessive testing and unnecessary infrastructure will be avoided.
10. The application will be considered ready once its essential workflows function correctly.

---

## 13. Complete Integration Architecture

```mermaid id="6zl3x7"
flowchart TB
    A["Student Portal"] --> B["FastAPI Backend"]
    C["Private Admin Portal"] --> D["Private Admin Backend"]

    B --> E["Authentication and Student Identity"]
    E --> F["Backend Services"]

    F --> G[("PostgreSQL + pgvector")]
    F --> H[("Redis Cache")]

    F --> I["AI Agent"]
    I --> J["Gemini API"]
    I --> K["Academic Backend Tools"]
    K --> F

    D --> G
    D --> H

    L["Integration and Testing"] -.-> B
    L -.-> D
    L -.-> G
    L -.-> H
    L -.-> I
```

