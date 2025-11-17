# Model Layer

Guidely uses a single lightweight class — `DatabaseManager` — to manage the entire lifecycle of the SQLite database, schema initialization, and per-table model modules. This design balances simplicity, modularity, and performance for a small-to-medium-scale application.

Key features of the model layer:
- **Single Shared DB Connection:**
DatabaseManager creates one SQLite connection that is shared across all model modules. This reduces overhead from repeatedly opening/closing connections and ensures transactional consistency across related operations.
- **Automatic Schema Initialization:**
On first run, DatabaseManager checks for the existence of the required tables. If they do not exist, it reads the SQL schema file (guidely_api.sql) and initializes the database automatically. This makes setup seamless for developers and reduces manual setup errors.
- **Modular Table Access:**
Each table is wrapped in a small, focused model class:
  - `UserDB` → user accounts and authentication
  - `SessionDB` → login sessions
  - `FileDB` → uploaded file metadata
  - `ChunkDB` → file chunks used for embedding
  - `ConversationDB` → chat threads
  - `QuestionDB` → user questions and LLM answers
  - `QuestionChunkDB` (via QuestionDB) → links questions to their source chunks

This modular approach isolates table logic, making it easier to test, maintain, and extend.

- **FastAPI Integration:**
The singleton `DatabaseManager` can be injected into FastAPI endpoints via the `Depends()` system. This allows all endpoints to share the same database connection without manually passing it around, ensuring consistent state and simplifying dependency management.
- **Separation of Concerns:**
The model layer **only handles persistence** — storing, querying, and updating structured data. It does not handle search, embedding, or vector indexing. `FAISS` and `LLM` operations are performed entirely in the service layer, which reads chunks from the database, builds/queries indices, generates answers, and then persists results back into the model layer. This clear separation improves maintainability and allows the model layer to remain simple and lightweight.
- **Consistency & Deduplication:**
Tables like `chunks` and `questions` include `content_hash` fields to prevent duplicates. Views like `files_chunks` and `questions_chunks` simplify queries that join multiple tables, reducing repetitive SQL logic in the service layer.

- **Extensibility:**
Adding new tables or modules is straightforward: create a new model class, add it to `DatabaseManager`, and extend the schema file. Existing service layer code can immediately leverage the new module without major refactoring.

## Schema and Models

### UserDB
User management, authentication, and basic account tracking.
```sql
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    user_type TEXT CHECK(user_type IN ('admin', 'user', 'reader')) NOT NULL,
    is_active BOOLEAN DEFAULT 1,
    last_login DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

**Python representation:**
- Pydantic Models:
   - `UserBase` → shared fields for user info (`username`, `email`, `user_type`, `is_active`)
   - `UserCreate` → input when creating a user (adds `password`)
   - `User` → full representation including `id`, `created_at`, `last_login`
- DB Class: `UserDB`
   - Inserts users (`insert_user`) with hashed password
   - Fetches users by `id`, `username`, or `email`
   - Updates `last_login`
   - Validates credentials with password hashing

#### password Handling
The **model layer** is responsible for securely handling user passwords. All hashing and validation logic is encapsulated in `UserDB` so that the service layer or API routes do **not** need to worry about encryption details.

**Key points:**

1. **Password hashing on insert**

   * When creating a new user, the `UserDB.insert_user()` method automatically hashes the plaintext password using `bcrypt` via `passlib`.
   * Passwords are truncated to 72 bytes before hashing to comply with bcrypt’s limitations:

   ```python
   def hash_password(password: str) -> str:
       password_bytes = password.encode("utf-8")
       truncated = password_bytes[:72]
       return pwd_context.hash(truncated)
   ```

2. **Validation on login**

   * `UserDB.validate_user(username, password)` retrieves the hashed password from the database and verifies it securely.
   * Returns the Pydantic `User` object if the password is correct, otherwise `None`.

3. **Consistent handling**

   * All password operations (hashing, verification) are centralized in the model layer.
   * Ensures consistency across all parts of the app and prevents mistakes like storing plaintext passwords or using inconsistent hashing methods.

### SessionDB
Tracks user logins, activity, and session validity.
```sql
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME,
    expires_at DATETIME,
    is_valid BOOLEAN DEFAULT 1,
    FOREIGN KEY(user_id) REFERENCES users(id)
);
```

**Python representation:**
- Pydantic Models:
   - `SessionBase` → `user_id`, `started_at`, `last_activity`, `expires_at`, `is_valid`
   - `Session` → adds `id`
- DB Class: `SessionDB`
   - Create sessions on login
   - Update `last_activity`
   - Invalidate sessions
   - Fetch active sessions for a user

### Important Note:
- The session token (id) is generated by the service layer, not the model layer.
- In the auth service:
```python
import secrets

# Generate a secure 32-byte token
session_token = secrets.token_hex(32)
```

- Workflow:
    1. User logs in → service layer validates credentials via `UserDB.validate_user()`
    2. Service layer generates a `session_token`
    3. Service layer persists the token using `SessionDB.create_session(user_id, session_token)`
    4. Token is returned to the client for subsequent requests

**Design Benefit:**
- Keeps the model layer purely data-focused
- Delegates security, token creation, and expiration logic to the service layer

### FileDB
Track uploaded files and their processing status. FAISS indexing happens in service layer, but FileDB stores metadata and paths.
```sql
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    upload_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    format TEXT,
    size INTEGER,
    path TEXT,
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending','indexed','failed')),
    error_message TEXT,
    version INTEGER DEFAULT 1,
    is_valid INTEGER DEFAULT 1 CHECK(is_valid IN (0,1)),
    FOREIGN KEY(user_id) REFERENCES users(id),
    UNIQUE(filename, version)
);
```

**Python representation:**
- Pydantic Models:
   - `FileBase` → base file metadata: `filename`, `user_id`, `format`, `size`, `status`, `version`, etc.
   - `FileCreate` → inherits from `FileBase`, used for file creation
   - `File` → extends `FileBase` and adds `id` and `upload_date`
   - `FileWithChunks` → `File` + a list of `Chunk` objects for retrieval of file content
- DB Class: `FileDB`
   - Insert files and track metadata
   - Query files by ID, user, filename, or status
   - Fetch a file along with all its chunks (`FileWithChunks`)
   - Update status, validity, or metadata
   - Handles versioning: each upload can increment the version; previous versions are marked invalid or removed

### ChunkDB
Stores content split into embedding-ready pieces. Service layer reads chunks to feed into FAISS.
```sql
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    size INTEGER,
    page INTEGER,
    header TEXT,
    paragraph_index INTEGER,
    content_hash TEXT NOT NULL,
    FOREIGN KEY(file_id) REFERENCES files(id),
    UNIQUE(file_id, chunk_index),
    UNIQUE(content_hash)
);
```

**Python representation:**
- Pydantic Models:
   - `ChunkBase` → `text`, `size`, `page`, `header`
   - `ChunkCreate` → fields needed on creation
   - `Chunk` → adds `id` and `file_id`
- DB Class: `ChunkDB`
   - Insert chunks for a file
   - Fetch chunks by `file`, `content_hash`, or `index`
   - Supports deduplication via `content_hash`

### ConversationDB
Organize question/answer threads per user.
```sql
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT DEFAULT 'New Conversation',
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME,
    FOREIGN KEY(user_id) REFERENCES users(id)
);
```

**Python representation:**
- Pydantic Models:
   - `ConversationBase` → `user_id`, `title`, `last_activity`
   - `ConversationCreate` → input on creation
   - `Conversation` → adds `id` and `started_at`
- DB Class: `ConversationDB`
   - Create new conversation
   - Update `last_activity`
   - Fetch by user, ID, or recency

### QuestionDB
Persistent storage of Q&A and metadata. Service layer handles embedding, FAISS lookup, and answer generation.

```sql
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    vector_id TEXT,
    content_hash TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(conversation_id) REFERENCES conversations(id)
);
```

**Python representation:**
- Pydantic Models:
   - `QuestionBase` → `conversation_id`, `question`, `answer`, `vector_id`, `content_hash`
   - `QuestionCreate` → input when adding new question/answer
   - `Question` → adds `id` and `created_at`
- DB Class: `QuestionDB`
   - Insert new questions and answers (typically generated by the LLM)
   - Fetch questions by:
      - Conversation ID
      - Question ID
      - Content hash (to detect duplicate questions)
   - Link questions to chunks via a `question_chunks` table for context tracking

**Design Considerations**

* The **model layer only persists data**; it does **not** generate embeddings or perform similarity searches.
* The **service layer** is responsible for:

  * Generating answers using an LLM
  * Creating embeddings and storing them in FAISS
  * Looking up similar questions via vector search to prevent redundant computation
* This design allows **fast retrieval of previously asked questions** and reduces unnecessary LLM calls.

## DatabaseManager
The `DatabaseManager` class is the **core of the model layer** in Guidely. Its primary responsibilities are:

1. **Managing the SQLite database connection**

   * Ensures a single shared connection (`self.connection`) across all model modules.
   * Uses `sqlite3.Row` as the row factory to simplify fetching rows as dict-like objects.

2. **Initializing per-table model classes**

   ```python
   self.userDB = UserDB(self.connection)
   self.sessionDB = SessionDB(self.connection)
   self.conversationDB = ConversationDB(self.connection)
   self.questionDB = QuestionDB(self.connection)
   self.fileDB = FileDB(self.connection)
   self.chunkDB = ChunkDB(self.connection)
   ```

   **Advantages:**

   * Each table has a **dedicated, modular class** with methods for CRUD operations.
   * Keeps the model layer **organized and maintainable**.
   * Allows each module to encapsulate table-specific logic without polluting the DatabaseManager.

3. **Automatic schema creation**

   ```python
   if not self._has_schema():
       print("Schema not found — initializing database...")
       self.initialize()
   ```

   * On first run, the database schema is automatically created from `guidely_api.sql`.
   * No need for manual migration scripts for initial setup.

---

### **Singleton Design Pattern**

`DatabaseManager` is implemented as a **singleton**:

```python
_instance = None

@classmethod
def get(cls):
    if cls._instance is None:
        db_path = "guidely_api.db"
        schema_path = Path(__file__).parent / "guidely_api.sql"
        cls._instance = cls(db_path=db_path, schema_path=schema_path)
    return cls._instance
```

**Advantages of Singleton in this context:**

* Guarantees a **single DB connection** across the app.
* Prevents multiple concurrent SQLite connections, which can cause:

  * Locks
  * Inconsistent state
  * Excess memory usage
* Ensures **shared state** for modules (`userDB`, `fileDB`, etc.), so they all see the same data.

---

#### **Example: Using DatabaseManager in FastAPI via Dependency Injection**

FastAPI allows us to inject dependencies via the `Depends` system:

```python
from fastapi import FastAPI, Depends
from models.database import DatabaseManager

app = FastAPI()

# Dependency provider
def get_db():
    db = DatabaseManager.get()
    try:
        yield db
    finally:
        db.close()  # optional, usually handled by app lifecycle
```

**Using it in a route:**

```python
@app.post("/users/")
def create_user(user_data: UserCreate, db: DatabaseManager = Depends(get_db)):
    return db.userDB.insert_user(user_data)
```

**Explanation:**

1. `Depends(get_db)` ensures the route receives the **singleton DatabaseManager instance**.
2. The route can access **any table module** through the instance:

   ```python
   db.userDB
   db.sessionDB
   db.fileDB
   ```
3. No need to manually manage database connections or instantiate each table module.

---

### **Key Takeaways**

| Feature                             | Benefit                                                                           |
| ----------------------------------- | --------------------------------------------------------------------------------- |
| Singleton (`_instance`)             | One shared connection, avoids multiple DB objects                                 |
| Model initialization in constructor | Centralized, modular access to all tables (`UserDB`, `FileDB`, etc.)              |
| Automatic schema creation           | First-run DB setup is seamless                                                    |
| FastAPI dependency injection        | Easy, safe access in routes without recreating connections                        |
| Encapsulation                       | Each table module handles its own CRUD logic; `DatabaseManager` orchestrates them |

