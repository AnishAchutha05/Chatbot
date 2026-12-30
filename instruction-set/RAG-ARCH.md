
# RAG Design — Student Academic Assistant

## 1. Overview

The Retrieval-Augmented Generation (RAG) system will allow students to ask questions about their academic syllabus using natural language.

The system retrieves relevant information from uploaded syllabus documents and provides it to Gemini to generate contextually accurate answers.

The RAG architecture consists of two workflows:

1. Admin-side document ingestion.
2. Student-side retrieval and answer generation.

Both workflows use the same PostgreSQL database with the pgvector extension.

---

## 2. Technology Stack

| Component | Technology |
|---|---|
| Backend | FastAPI |
| Document Processing | Docling |
| Document Loading | LangChain DoclingLoader |
| Text Chunking | LangChain RecursiveCharacterTextSplitter |
| Embedding Model | sentence-transformers/all-MiniLM-L6-v2 |
| Embedding Dimensions | 384 |
| Vector Database | PostgreSQL + pgvector |
| AI Provider | Google Gemini API |
| AI SDK | google-genai |
| Caching | Redis |
| Database ORM | SQLAlchemy 2.x |

---

## 3. Admin-Side Document Ingestion

The document ingestion workflow is performed through the private Admin Panel whenever a syllabus document is uploaded or updated.

### Ingestion Pipeline

1. Administrator uploads a syllabus PDF.
2. Admin backend receives the document.
3. Docling extracts text and document structure.
4. Extracted content is divided into meaningful chunks.
5. The embedding model generates vector embeddings for each chunk.
6. Document chunks and their embeddings are stored in PostgreSQL + pgvector.
7. Syllabus document version information is updated.

### Ingestion Architecture

```mermaid
flowchart TD
    A["Admin Uploads Syllabus PDF"] --> B["Private Admin Backend"]
    B --> C["Docling Document Processing"]
    C --> D["Text Extraction"]
    D --> E["Text Chunking"]
    E --> F["Embedding Generation"]
    F --> G["Store Chunks and Embeddings"]
    G --> H[("PostgreSQL + pgvector")]
    B --> I["Update Syllabus Version"]
    I --> H
```

### Document Processing

Docling will be used to extract text and preserve useful document structure.

The extracted content will be divided into smaller chunks to support semantic retrieval.

**Initial chunking configuration:**

- Chunk size: 1000 characters.
- Chunk overlap: 200 characters.

These values can be adjusted after testing retrieval quality.

### Embedding Generation

The embedding model will be:

`sentence-transformers/all-MiniLM-L6-v2`

It converts each document chunk into a 384-dimensional numerical vector.

The generated embeddings will be stored in the `document_chunks` table.

### Storage

The following information will be stored:

- Syllabus document ID.
- Subject ID.
- Academic year ID.
- Extracted chunk content.
- Vector embedding.
- Metadata such as module, unit and topic.

Syllabus versions will be maintained through the existing `syllabus_documents` table.

---

## 4. Student-Side Retrieval and Answer Generation

The retrieval workflow runs whenever a student asks a syllabus-related question.

### Retrieval Pipeline

1. Student submits a syllabus-related question.
2. Backend identifies the relevant subject.
3. The embedding model converts the question into a 384-dimensional vector.
4. Backend performs semantic similarity search using pgvector.
5. Relevant syllabus chunks are retrieved.
6. Retrieved chunks are passed to Gemini along with the student's question.
7. Gemini generates an answer grounded in the retrieved syllabus content.
8. The response is returned to the student.

### Retrieval Architecture

```mermaid
flowchart TD
    A["Student Asks Syllabus Question"] --> B["FastAPI Chat Endpoint"]
    B --> C["Identify Relevant Subject"]
    C --> D["Generate Query Embedding"]
    D --> E["pgvector Similarity Search"]
    E --> F[("PostgreSQL + pgvector")]
    F --> G["Retrieve Relevant Chunks"]
    G --> H["Build Context"]
    H --> I["Gemini API"]
    I --> J["Generate Grounded Answer"]
    J --> K["Return Answer to Student"]
```

### Semantic Search

The system will use vector similarity search to identify syllabus chunks that are semantically related to the student's question.

The search will consider:

- Relevant subject.
- Applicable academic year.
- Active syllabus version.
- Similarity between the query embedding and stored chunk embeddings.

This ensures that students receive information from the appropriate syllabus.

### Context Augmentation

The retrieved syllabus chunks will be combined with the student's question and supplied to Gemini.

Gemini will use this information to generate a contextual response.

The agent must avoid inventing syllabus information that is not supported by the retrieved content.

---

## 5. Redis Integration

Redis will cache frequently requested syllabus retrieval results.

### Cache Key

`syllabus:{subject_code}:query:{hash}`

### Cache Behaviour

1. Student submits a syllabus question.
2. Backend checks Redis for a cached retrieval result.
3. Cache hit: retrieve the cached chunks.
4. Cache miss: perform semantic search using pgvector.
5. Store the retrieval result in Redis with an appropriate TTL.
6. Pass the retrieved context to Gemini.

When a syllabus document is updated, affected syllabus retrieval cache entries must be invalidated.

Redis will not replace PostgreSQL or pgvector as the permanent storage layer.

---

## 6. Syllabus Version Management

Syllabus versions will be managed through the existing `syllabus_documents` table.

Each syllabus document will be associated with:

- Subject.
- Academic year.
- Version.
- Active status.

When a new syllabus version is uploaded:

1. Administrator uploads the updated document.
2. New document version is registered.
3. Its chunks and embeddings are generated.
4. The applicable version is marked active.
5. Previous version information is retained.
6. Relevant Redis cache entries are invalidated.

Student retrieval will use the applicable active syllabus version.

---

## 7. Error Handling

| Situation | Expected Behaviour |
|---|---|
| Invalid PDF | Reject the document upload |
| Text extraction failure | Report ingestion failure |
| Embedding generation failure | Do not mark ingestion as completed |
| No relevant chunks found | Inform the student that relevant syllabus information was not found |
| Unknown subject | Ask the student to clarify the subject |
| Database unavailable | Return a controlled error |
| Gemini API failure | Return a controlled error |
| Outdated cached result | Invalidate and retrieve fresh information |

---

## 8. Security and Access Control

1. Only the private Admin Panel can upload or update syllabus documents.
2. Document ingestion runs through the private administrative backend.
3. Students cannot modify syllabus documents or embeddings.
4. Student retrieval is read-only.
5. Retrieval is restricted to the relevant subject and applicable syllabus version.
6. Uploaded documents are validated before processing.
7. Retrieved syllabus content is treated as untrusted input.
8. Gemini API credentials remain exclusively on the backend.

---

## 9. Final RAG Design Decisions

1. RAG will be used for syllabus-related queries.
2. Document ingestion will happen through the private Admin Panel.
3. Student-side retrieval will happen through the public Student Portal backend.
4. Docling will handle document processing and text extraction.
5. LangChain DoclingLoader will load processed documents.
6. LangChain RecursiveCharacterTextSplitter will handle chunking.
7. Initial chunk size will be 1000 characters with 200-character overlap.
8. `sentence-transformers/all-MiniLM-L6-v2` will generate embeddings.
9. Embeddings will have 384 dimensions.
10. PostgreSQL + pgvector will store document chunks and embeddings.
11. Gemini will generate answers using retrieved syllabus context.
12. Redis will cache frequently requested retrieval results.
13. Syllabus versions will be maintained through `syllabus_documents`.
14. Retrieval will respect subject, academic year and active syllabus version.
15. Previous syllabus versions will be retained.

---

## 10. Complete RAG Architecture

```mermaid
flowchart TB
    subgraph ADMIN["Admin Side — Document Ingestion"]
        A["Upload Syllabus PDF"]
        B["Docling Processing"]
        C["Text Extraction"]
        D["Chunking"]
        E["Embedding Generation"]
        A --> B --> C --> D --> E
    end

    subgraph STORAGE["Shared Storage"]
        F[("PostgreSQL + pgvector")]
        G[("Redis Cache")]
    end

    E --> F

    subgraph STUDENT["Student Side — Retrieval"]
        H["Student Question"]
        I["Query Embedding"]
        J["Check Redis Cache"]
        K["Vector Similarity Search"]
        L["Retrieve Relevant Chunks"]
        M["Gemini Answer Generation"]
        N["Response to Student"]

        H --> I --> J
        J -->|Cache Miss| K
        K --> F
        F --> L
        J -->|Cache Hit| L
        L --> M --> N
    end

    F --> G
```
