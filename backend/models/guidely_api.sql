-- =====================
-- Users Table
-- =====================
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

-- =====================
-- Sessions Table
-- =====================
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME,
    expires_at DATETIME,
    is_valid BOOLEAN DEFAULT 1,
    FOREIGN KEY(user_id) REFERENCES users(id)
);

-- =====================
-- Files Table (Admin uploads)
-- =====================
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

-- =====================
-- Chunks Table (document pieces for embedding)
-- =====================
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

-- =====================
-- Conversations Table
-- =====================
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT DEFAULT 'New Conversation',
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME,
    FOREIGN KEY(user_id) REFERENCES users(id)
);

-- =====================
-- Questions Table (tracks all user or reader questions)
-- =====================
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    vector_id TEXT,
    content_hash TEXT NOT NULL UNIQUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(conversation_id) REFERENCES conversations(id)
    UNIQUE(content_hash)
);

-- =====================
-- Question ↔ Chunk Link (for source tracking)
-- =====================
CREATE TABLE IF NOT EXISTS question_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL,
    chunk_id INTEGER NOT NULL,
    snippet TEXT,
    FOREIGN KEY(question_id) REFERENCES questions(id),
    FOREIGN KEY(chunk_id) REFERENCES chunks(id),
    UNIQUE(question_id, chunk_id)
);

-- =====================
-- users and sessions
-- =====================
CREATE VIEW IF NOT EXISTS users_sessions AS
SELECT 
    u.id AS user_id,
    u.username,
    u.email,
    u.user_type,
    u.is_active,
    s.id AS session_id,
    s.started_at AS session_start,
    s.last_activity AS session_last_activity,
    s.expires_at AS session_expiry,
    s.is_valid AS session_is_valid
FROM users u
JOIN sessions s ON s.user_id = u.id;

-- =====================
-- files and chunks
-- =====================
CREATE VIEW IF NOT EXISTS files_chunks AS
SELECT 
    f.id AS file_id,
    f.filename,
    f.version,
    f.is_valid,
    f.upload_date,
    f.status AS file_status,
    f.user_id,
    c.id AS chunk_id,
    c.chunk_index,
    c.text AS chunk_text,
    c.size AS chunk_size,
    c.page,
    c.header,
    c.paragraph_index
FROM files f
JOIN chunks c ON c.file_id = f.id;

-- =====================
-- conversation and questions
-- =====================
CREATE VIEW IF NOT EXISTS conversations_questions AS
SELECT 
    c.id AS conversation_id,
    c.title AS conversation_title,
    q.id AS question_id,
    q.question,
    q.answer,
    q.created_at AS question_created_at
FROM conversations c
JOIN questions q ON q.conversation_id = c.id;

-- =====================
-- questions and chunks
-- =====================
CREATE VIEW IF NOT EXISTS questions_chunks AS
SELECT 
    q.id AS question_id,
    q.question,
    q.answer,
    qc.chunk_id,
    c.text AS chunk_text,
    qc.snippet,
    c.page,
    c.header
FROM questions q
JOIN question_chunks qc ON qc.question_id = q.id
JOIN chunks c ON c.id = qc.chunk_id;
