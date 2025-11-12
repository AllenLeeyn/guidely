# System Spec

## Stack
Frontend: React (Q&A dashboard)
- Search: input question → show answer + source snippets/files
- Admin: upload/edit docs, trigger reindex

Backend: FastAPI
- /upload → store docs + embeddings
- /search → vector search + answer + refs
- Clean JSON, handle errors (empty query, no docs, timeout)

AI: OpenAI API  
DB: FAISS or Pinecone (vectors) + SQLite (metadata)

## Flow
1. Ingest docs → extract text  
2. Split into chunks (500–1000 tokens)  
3. Embed via OpenAI → store in vector DB  
4. On query:  
   - Embed question  
   - Retrieve top-k chunks (similarity)  
   - Send chunks + question to LLM  
   - Return concise answer + source refs (file/snippet)

## Features
- Index + search company docs  
- LLM answers with cited sources  
- Add/edit/reindex content  
- View ranked results + origins

## File Structure
```
guidely/
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/    # UI parts
│       ├── pages/         # main views
│       ├── services/      # API to backend
│       └── App.jsx
│
├── backend/
│   ├── main.py
│   ├── routes/            # endpoints
│   │   ├── documents.py   # upload / reindex
│   │   ├── search.py      # Q&A / search
│   │   └── auth.py        # login / logout
│   ├── core/              # config + security
│   │   ├── config.py
│   │   └── security.py
│   ├── models/            # DB models + schema
│   │   ├── *.py (chunk, file, question, user, etc.)
│   │   ├── guidely_api.sql
│   │   └── guidely_api.db
│   ├── services/
│   │   └── embeddings.py  # vector + OpenAI
│   └── data/sample-docs/  # example txt files
│
├── requirements.txt
├── README.md
└── .env
```

## Database Schema
quidely_api.sql
```
users(id, username, email, password_hash, user_type[admin|user|reader], is_active, last_login, created_at);
sessions(id, user_id→users.id, started_at, last_activity, expires_at, is_valid);
files(id, filename, user_id→users.id, upload_date, format, size, path, status[pending|indexed|failed], error_message, version, is_valid);
chunks(id, file_id→files.id, chunk_index, text, size, page, header, paragraph_index, content_hash);
conversations(id, user_id→users.id, title, started_at, last_activity);
questions(id, conversation_id→conversations.id, question, answer, vector_id, content_hash, created_at);
question_chunks(id, question_id→questions.id, chunk_id→chunks.id, snippet);
```

## ORM Models
db.py
```
class DatabaseManager:
    db_path: str
    schema_path: str
    connection: sqlite3.Connection
    userDB: UserDB
    sessionDB: SessionDB
    conversationDB: ConversationDB
    questionDB: QuestionDB
    fileDB: FileDB
    
    
    def __init__(self, db_path: str, schema_path: str):
    def _has_schema(self) -> bool:
    def initialize(self):
    def close(self):
    
    @classmethod
    def get(cls):
```

user.py
```
class UserBase(BaseModel):
    username: str
    email: EmailStr
    user_type: str
    is_active: Optional[bool] = True


class UserCreate(UserBase):
    password: str


class User(UserBase):
    id: int
    last_login: Optional[datetime]
    created_at: datetime

class UserDB:
    def __init__(self, conn: sqlite3.Connection):
    def insert_user(self, user: UserCreate) -> User:
    def select_user_by_id(self, user_id: int) -> Optional[User]:
    def update_last_login(self, user_id: int) -> None:
    def validate_user(self, username: str, password: str) -> Optional[User]:
```

session.py
```
class SessionBase(BaseModel):
    user_id: int
    session_id: str
    is_valid: bool = True
    expires_at: Optional[datetime] = None


class Session(SessionBase):
    started_at: datetime
    last_activity: Optional[datetime]

class SessionDB:
    def __init__(self, conn: sqlite3.Connection):
    def insert_session(self, session: SessionBase) -> Session:
    def select_session_by_id(self, session_id: str) -> Optional[Session]:
    def validate_session(self, session: Session) -> bool:
    def select_user_last_session(self, user_id: int) -> Optional[Session]:
    def update_last_activity(self, session_id: str) -> None:
    def invalidate_session(self, session_id: str) -> bool:
    def select_sessions_for_user(self, user_id: int) -> List[Session]:
```

file.py
```
class FileBase(BaseModel):
    filename: str
    user_id: int
    format: Optional[str] = None
    size: Optional[int] = None
    status: str = 'pending'
    error_message: Optional[str] = None
    version: int = 1
    is_valid: bool = True 


class FileCreate(FileBase):
    pass


class File(FileBase):
    id: int
    upload_date: datetime


class FileWithChunks(File):
    chunks: List[Chunk] = []

class FileDB:
    def __init__(self, conn: sqlite3.Connection):
    def insert_file(self, file: FileCreate) -> File:
    def select_file_by_id(self, file_id: int) -> Optional[File]:
    def select_files_by_user(self, user_id: int) -> List[File]:
    def select_files_by_status(self, status: str) -> List[File]:
    def select_file_with_chunks(self, file_id: int) -> Optional[FileWithChunks]:
    def update_file_status(self, file_id: int, status: str, error_message: Optional[str] = None) -> bool:
    def update_file_validity(self, file_id: int, is_valid: bool) -> bool:
```

chunk.py
```
class ChunkBase(BaseModel):
    file_id: int
    chunk_index: int
    text: str
    size: Optional[int] = None
    page: Optional[int] = None
    header: Optional[str] = None
    paragraph_index: Optional[int] = None


class Chunk(ChunkBase):
    id: int

class ChunkDB:
    def __init__(self, conn: sqlite3.Connection):
    def insert_chunk(self, chunk: ChunkBase) -> Chunk:
    def insert_chunks(self, chunks: List[ChunkBase]) -> List[Chunk]:
    def select_chunk_by_id(self, chunk_id: int) -> Optional[Chunk]:
    def select_chunks_by_file(self, file_id: int) -> List[Chunk]:
    def update_chunk_text(self, chunk_id: int, text: str) -> bool:
    def update_chunk_metadata(self, chunk: Chunk) -> bool:
    def delete_chunk(self, chunk_id: int) -> bool:
    def delete_chunks_by_file_id(self, file_id: int) -> bool:
```

conversation.py
```
class ConversationBase(BaseModel):
    user_id: int
    title: Optional[str] = "New Conversation"
    last_activity: Optional[datetime] = None


class ConversationCreate(ConversationBase):
    pass


class Conversation(ConversationBase):
    id: int
    started_at: datetime

class ConversationDB:
    def __init__(self, conn: sqlite3.Connection):
    def insert_conversation(self, conversation: ConversationCreate) -> Conversation:
    def select_conversation_by_id(self, conversation_id: int) -> Optional[Conversation]:
    def select_conversations_by_user(self, user_id: int) -> List[Conversation]:
    def update_conversation_title(self, conversation_id: int, title: str) -> bool:
    def update_conversation_last_activity(self, conversation_id: int, last_activity: datetime) -> bool:
    def delete_conversation(self, conversation_id: int) -> bool:
```

question.py
```
class QuestionBase(BaseModel):
    conversation_id: int
    question: str
    answer: str


class QuestionCreate(QuestionBase):
    pass


class Question(QuestionBase):
    id: int
    vector_id: Optional[str] = None
    content_hash: str
    created_at: datetime

    
class QuestionChunkBase(BaseModel):
    question_id: int
    chunk_id: int
    snippet: Optional[str] = None


class QuestionChunk(QuestionChunkBase):
    id: int


class QuestionWithChunks(Question):
    chunks: List[QuestionChunk] = []


class QuestionDB:
    def __init__(self, conn: sqlite3.Connection):
    def insert_question(self, question: QuestionCreate, vector_id: Optional[str] = None) -> Question:
    def insert_question_chunks(self, chunks: List[QuestionChunkBase]) -> List[QuestionChunk]:
    def select_question_by_id(self, question_id: int) -> Optional[Question]:
    def select_questions_by_conversation(self, conversation_id: int) -> List[Question]:
    def select_question_with_chunks(self, question_id: int) -> Optional[QuestionWithChunks]:
    def update_question_answer(self, question_id: int, answer: str) -> bool:
    def delete_question_chunks(self, question_id: int) -> bool:
    def delete_question(self, question_id: int) -> bool:
```

#### **Chunking Strategy**
**split a document’s text into logical, embedding-friendly chunks** using both **semantic structure** (headers, paragraphs, and pages) and **quantitative word limits**.

1. Detect document structure such as:

   * Headers (`H1`, `H2`, etc.)
   * Paragraphs (`PR`)
   * Page breaks (`PG`)
2. Create chunks that:

   * Contain **at least 500 words**, and
   * Do **not exceed 1,000 words**.
3. Always start a new chunk when encountering:

   * A new top-level or second-level header (`H1`, `H2`)
   * A new page marker

#### **Annotation Rules**

Use explicit bracketed markers to indicate document structure.
The markers make the text human-readable and machine-parsable for later embedding.

| Marker                       | Purpose           | Example                      |
| ---------------------------- | ----------------- | ---------------------------- |
| `[FILE: filename]`           | File start        | `[FILE: README.md]`          |
| `[PG: n]` / `[PG_END]`       | Page start/end    | `[PG: 1]`                    |
| `[H1: title]`, `[H2: title]` | Section headers   | `[H1: Introduction]`         |
| `[CHUNK: n]` / `[CHUNK_END]` | Chunk boundaries  | `[CHUNK: 2]` … `[CHUNK_END]` |
| `[PR: n]` / `[PR_END]`       | Paragraph markers | `[PR: 4]` … `[PR_END]`       |

Each chunk should include:

* Headers that apply to it
* Paragraphs belonging to that header
* The proper `[CHUNK]` start and end tags

#### **Chunk Metadata**

For each chunk, also produce a small JSON object containing:

* The file name
* Chunk index (`chunk_id`)
* Page number
* Headers in the chunk
* Paragraph indices
* Word count
* The plain text (without markers)
* The raw annotated text (with markers)

#### **Example Output**

```
[FILE: README.md]
[PG: 1]

[CHUNK: 1]
[H1: Introduction]
[PR: 1]
AI-driven document systems require structured embeddings for retrieval.
[PR_END]
[CHUNK_END]

[CHUNK: 2]
[H2: Chunking Strategy]
[PR: 2]
We split documents by logical sections and paragraphs.
[PR_END]
[CHUNK_END]

[PG_END]
```

Example metadata for `[CHUNK: 2]`:

```json
{
  "file": "README.md",
  "chunk_id": 2,
  "page": 1,
  "headers": ["Chunking Strategy"],
  "paragraphs": [2],
  "word_count": 643,
  "text": "We split documents by logical sections and paragraphs.",
  "markers": "[H2: Chunking Strategy][PR:2]"
}
```
