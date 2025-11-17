# Controller Layer

This document describes the **Controller Layer** of the application, which handles **HTTP request routing, request validation, authentication/authorization, and orchestration of services**. The controllers are implemented using **FastAPI** and provide the API endpoints for the frontend or other consumers.

### Authentication (`auth.py`)

Handles **user authentication, session management, and account creation**.

#### Endpoints

| Route              | Method | Description                                                                                             |
| ------------------ | ------ | ------------------------------------------------------------------------------------------------------- |
| `/api/auth/login`  | POST   | Authenticates a user. If a session exists, it reuses it. Returns user info and sets a session cookie.   |
| `/api/auth/logout` | POST   | Invalidates the current session token and deletes the session cookie.                                   |
| `/api/auth/check`  | GET    | Checks if a session is valid and returns the current user's information.                                |
| `/api/auth/signup` | POST   | Creates a new user account (`user_type='user'`) and immediately logs the user in with a session cookie. |

**Key behaviors:**

* Uses secure, HTTP-only session cookies.
* Invalidates old sessions on login.
* Sanitizes input to prevent injection/XSS attacks.
* Returns structured responses with user info.

---

### File Management (`files.py`)

Handles **uploading, annotation, editing, and indexing of files**, along with chunking and FAISS integration.

#### Endpoints

| Route                       | Method | Description                                                                               |
| --------------------------- | ------ | ----------------------------------------------------------------------------------------- |
| `/api/file/upload`          | POST   | Upload a file, save it to disk, insert metadata in the DB, annotate the file. Admin only. |
| `/api/file/index/{file_id}` | POST   | Chunk an annotated file and add embeddings to FAISS. Admin only.                          |
| `/api/file/edit/{file_id}`  | GET    | Retrieve the content of an annotated file for editing. Admin only.                        |
| `/api/file/edit/{file_id}`  | POST   | Save edited content and mark the file as pending re-indexing. Admin only.                 |

**Key behaviors:**

* Supports multiple file formats (`.txt`, `.md`, `.pdf`, `.docx`, `.html`).
* Sanitizes filenames to prevent path traversal and XSS.
* Handles versioning of files on re-upload or edit.
* Integrates with annotation and FAISS services.
* Admin-only access enforced via `require_admin`.

---

### Profile Management (`profile.py`)

Handles **retrieving user profiles**.

#### Endpoint

| Route          | Method | Description                                                                                           |
| -------------- | ------ | ----------------------------------------------------------------------------------------------------- |
| `/api/profile` | GET    | Returns the current user’s profile, including uploaded files and conversations. Admins see all files. |

**Key behaviors:**

* Uses `get_current_user` dependency to enforce authentication.
* Returns structured profile data with files and conversations.
* Admin users receive all files; regular users only see their own conversations.

---

### Conversational/Query API (`ask.py`)

Handles **AI-assisted question answering, FAISS-based retrieval, and conversation management**.

#### Endpoints

| Route                        | Method | Description                                                                                                                                                         |
| ---------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `/api/ask/new`               | POST   | Starts a **new conversation** with a question. Searches relevant chunks in FAISS, generates an AI answer, and stores the conversation and question.                 |
| `/api/ask/{conversation_id}` | POST   | Adds a question to an **existing conversation**. Retrieves relevant chunks from FAISS, generates an answer, and updates the conversation’s last activity timestamp. |
| `/api/ask/{conversation_id}` | GET    | Retrieves the **full question/answer history** for a given conversation, including associated chunks.                                                               |

#### Request / Response Examples

**Request:**

```json
POST /api/ask/new
{
  "question": "Explain the principles of neural networks."
}
```

**Response:**

```json
{
  "id": 101,
  "conversation_id": 42,
  "question": "Explain the principles of neural networks.",
  "answer": "Neural networks are algorithms designed to recognize patterns...",
  "content_hash": "abc123...",
  "vector_id": 55,
  "created_at": "2025-11-17T12:34:56Z",
  "chunks": [
    {
      "question_id": 101,
      "chunk_id": 7,
      "snippet": "[^1]: file1.txt | Introduction | Page 2 | distance=0.0123"
    },
    {
      "question_id": 101,
      "chunk_id": 12,
      "snippet": "[^2]: file2.md | Chapter 1 | Page 5 | distance=0.0345"
    }
  ]
}
```

### Key behaviors:

* **Authentication**: Requires a valid session (`get_current_user`).
* **Input validation**: Questions cannot be empty.
* **Deduplication**: Uses SHA-256 hash to check for previously asked questions.
* **FAISS integration**:

  * Searches top `k` relevant chunks.
  * Generates AI answer based on retrieved chunks.
* **Conversation management**:

  * New questions create a conversation with a short title derived from the question.
  * Existing conversations append new questions and update `last_activity`.
* **Performance metrics**: Adds processing time to answer for transparency.
* **Chunk references**: Stores human-readable snippet references for each chunk used in generating the answer.

---

### Utilities (`utils.py`)

Provides helper functions for the controller layer:

* `get_current_user` / `get_current_user_optional`: Fetch the user from the session token.
* `sanitize_input`: Escape HTML and remove scripts/event handlers to prevent XSS.
* `require_admin`: Verify the current user is an admin.
* `get_file_or_404`: Retrieve a file by ID or raise a 404 error.
* `build_chunk_reference_snippet`: Generate human-readable references for retrieved chunks.

**Key patterns:**

* Centralized session handling.
* Input sanitization for all user-provided data.
* Admin checks for protected routes.

---

### Common Patterns in the Controller Layer

1. **Dependency Injection** via FastAPI's `Depends` for DB access, authentication, and services.
2. **Structured Responses** using Pydantic models.
3. **Error Handling** with `HTTPException` for 4xx/5xx scenarios.
4. **Sanitization & Security**:

   * Input sanitization to prevent XSS.
   * Session tokens stored as HTTP-only cookies.
   * Admin-only routes enforced.
5. **File/Version Management**:

   * Files stored on disk with metadata in DB.
   * Versioning for uploads and edits.
   * Integration with annotation and FAISS services.
6. **Conversation Management**:

   * `ask.py` integrates vector search, AI answer generation, and conversation DB.
   * Efficient retrieval and storage of question/chunk mappings.
7. **Performance transparency**:

   * Measures and reports request processing time.
