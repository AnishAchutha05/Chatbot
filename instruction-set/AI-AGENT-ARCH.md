
# AI & Agent Architecture — Student Academic Assistant

## 1. Objective

The AI layer will allow students to interact with their academic information using natural language.

Instead of navigating different pages, students can ask questions such as:

- What is my attendance in BCS501?
- Which assignments are due this week?
- What is my current semester?
- How many subjects do I have?
- Explain a topic from my syllabus.
- What did we discuss in our previous conversation?

The AI agent will understand the student's request, identify the required information and retrieve it through controlled backend tools.

---

## 2. Technology Stack

| Component | Technology |
|---|---|
| AI Provider | Google Gemini API |
| AI SDK | `google-genai` |
| Backend | FastAPI |
| Agent Architecture | Single-agent architecture |
| Agent Communication | Gemini function/tool calling |
| Tool Execution | Python backend functions |
| Conversation History | PostgreSQL |
| Persistent Memory | PostgreSQL |
| Caching | Redis |
| Request Validation | Pydantic |
| Asynchronous Operations | Python `asyncio` |
| Response Streaming | Server-Sent Events (SSE) |

We will use Gemini as the only AI provider.

The exact Gemini model will be configurable rather than hardcoded throughout the application.

---

## 3. Agent Architecture

The system will contain one central AI agent responsible for understanding and handling student queries.

### Main Components

| Component | Responsibility |
|---|---|
| Chat Controller | Receives student messages |
| Context Manager | Retrieves relevant conversation history |
| AI Agent | Understands queries and decides what to do |
| Tool Registry | Defines available backend tools |
| Tool Executor | Executes selected tools |
| Response Generator | Produces the final conversational answer |
| Memory Manager | Maintains persistent student memories |

---

## 4. Agent Tool Architecture

The agent will not directly access PostgreSQL or Redis.

Instead, it will use predefined Python functions exposed through Gemini function calling.

### Proposed Tools

| Tool | Responsibility |
|---|---|
| `get_student_profile` | Retrieve student information |
| `get_academic_details` | Retrieve branch and semester information |
| `get_attendance` | Retrieve overall attendance |
| `get_subject_attendance` | Retrieve attendance for a particular subject |
| `get_assignments` | Retrieve student assignments |
| `get_assignment_details` | Retrieve individual assignment information |
| `get_subjects` | Retrieve enrolled subjects |
| `search_syllabus` | Request relevant syllabus information from the RAG service |

### Tool Execution Flow

1. Student sends a natural-language question.
2. Gemini determines whether a tool is required.
3. Gemini selects the appropriate tool.
4. Backend validates the tool arguments.
5. Backend executes the corresponding Python function.
6. The function retrieves information through the appropriate service.
7. Tool results are returned to Gemini.
8. Gemini generates a natural-language response.

**Important:** The backend obtains the student ID from the authenticated session. The agent cannot choose another student's identity.

---

## 5. Query Understanding and Routing

The agent will handle different categories of student queries.

| Query Category | Example | Handling |
|---|---|---|
| Student Information | What is my USN? | Student profile tool |
| Academic Information | Which semester am I in? | Academic details tool |
| Attendance | What's my attendance in BCS501? | Attendance tool |
| Assignments | What assignments are pending? | Assignment tool |
| Syllabus | Explain Unit 2 of BCS503 | RAG service |
| General Academic | Explain deadlock in operating systems | Gemini response |
| Conversation Follow-up | What was the topic we discussed earlier? | Conversation context and memory |

Gemini will identify the intent and decide whether it needs a backend tool, syllabus retrieval or a direct response.

We do not need a separate intent-classification model.

---

## 6. Conversation Context Management

The agent needs conversational context to understand follow-up questions.

For example:

**Student:** What is my attendance in BCS501?

**Chatbot:** Your attendance is 82%.

**Student:** What about BCS502?

The agent should understand that the student is asking for attendance again, rather than treating the second message as an unrelated question.

### Context Management

The Context Manager will:

1. Retrieve the current conversation from PostgreSQL.
2. Load relevant recent messages.
3. Include the necessary context in the Gemini request.
4. Maintain the conversation ID.
5. Save the new user message and assistant response.

Conversation history remains in PostgreSQL.

Redis will not be used for persistent conversation storage.

---

## 7. Persistent Memory Management

Conversation history and persistent memory serve different purposes.

- **Conversation history:** Stores the messages exchanged in a conversation.
- **Persistent memory:** Stores useful information from previous conversations that can help future interactions.

Our existing `memories` table will be used for persistent agent memory.

### Memory Workflow

1. Agent identifies potentially useful information from a conversation.
2. Memory Manager determines whether it is worth retaining.
3. Relevant memory is stored in PostgreSQL.
4. During future conversations, relevant memories can be retrieved.
5. Retrieved memories are added to the agent's context when useful.

Memory must remain associated with the authenticated student.

The agent should not automatically save every message as a permanent memory.

---

## 8. Response Generation and Streaming

The agent will generate responses using Gemini.

We will use Server-Sent Events (SSE) to stream responses to the frontend.

### Workflow

1. Student submits a message.
2. Backend processes the request.
3. Gemini generates the response.
4. Backend streams the response to the frontend.
5. Completed conversation messages are saved in PostgreSQL.

When tool calling is required, the backend executes the tool first and then continues generation with the tool result.

---

## 9. Error Handling and Fallback Behaviour

The agent must handle situations where it cannot provide an answer.

| Situation | Expected Behaviour |
|---|---|
| Information unavailable | Inform the student that the information is unavailable |
| Unknown subject code | Ask the student to clarify the subject |
| Gemini API failure | Return a controlled error message |
| Database unavailable | Inform the student that academic information is temporarily unavailable |
| Ambiguous query | Ask a clarification question |
| Unsupported request | Explain that the chatbot cannot perform that operation |
| Tool execution failure | Handle the error without exposing internal details |

The agent must not invent attendance percentages, assignment deadlines or other academic information.

---

## 10. AI Security and Restrictions

The agent will operate under controlled permissions.

1. No unrestricted SQL execution.
2. No direct database credentials exposed to Gemini.
3. No modification of academic records.
4. No access to another student's information.
5. No access to administrative operations.
6. No exposure of API keys or internal configuration.
7. Tool arguments must be validated by the backend.
8. Retrieved documents and user messages must be treated as untrusted content.
9. The agent must distinguish verified database information from general AI-generated explanations.

Gemini API credentials will remain exclusively on the backend.

---

## 11. Backend Module Integration

The AI layer will integrate with our previously approved backend modules.

| Existing Module | AI Layer Interaction |
|---|---|
| `chat` | Receives messages and manages conversations |
| `agent` | Coordinates Gemini and tool execution |
| `students` | Provides student information |
| `attendance` | Provides attendance information |
| `assignments` | Provides assignment information |
| `subjects` | Provides subject information |
| `syllabus` | Provides access to RAG retrieval |
| `cache` | Handles temporary cached results |

The AI agent will call application services rather than directly accessing database tables.

---

## 12. Final AI & Agent Design Decisions

1. Google Gemini API is the only AI provider.
2. A single-agent architecture will be used.
3. Gemini function calling will enable tool selection.
4. Python backend functions will execute agent tools.
5. Academic information will be retrieved through existing backend services.
6. The agent will not directly execute SQL queries.
7. Query understanding and routing will be handled by Gemini.
8. Conversation context will be managed through PostgreSQL.
9. Persistent memories will be stored in the existing `memories` table.
10. Redis will retain its existing caching responsibilities.
11. SSE will support streamed responses.
12. The agent will have read-only access to student academic information.
13. Syllabus queries will be delegated to the RAG service.
14. Unknown or unavailable academic information will not be fabricated.

---

## 13. Overall Architecture

```mermaid
flowchart TD
    A["Student Query"] --> B["FastAPI Chat Endpoint"]
    B --> C["Authentication & Student Identity"]
    C --> D["Conversation Context Manager"]
    D --> E["AI Agent - Gemini"]
    E --> F{"Does the query require a tool?"}
    F -->|No| G["Generate Direct Response"]
    F -->|Yes| H["Tool Selection"]
    H --> I["Backend Tool Execution"]
    I --> J["Academic Services / RAG Service"]
    J --> K["PostgreSQL / pgvector / Redis"]
    K --> L["Tool Result"]
    L --> E
    G --> M["Response Validation"]
    E --> M
    M --> N["Stream Response to Student"]
    N --> O["Save Conversation and Memory"]
```

