-- =====================
-- Users Table
-- =====================
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    username TEXT NOT NULL UNIQUE,
    email TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    user_type TEXT CHECK(user_type IN ('admin', 'user', 'reader')) NOT NULL,

    is_active BOOLEAN DEFAULT 1,       -- can disable admin/user accounts
    last_login DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================
-- Sessions Table
-- =====================
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,                 -- UUID, stored in cookie
    user_id INTEGER NOT NULL,            -- all sessions tied to a user (including reader)
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME,
    expires_at DATETIME,                 -- optional expiry timestamp
    is_valid BOOLEAN DEFAULT 1,          -- for logout / invalidation
    FOREIGN KEY(user_id) REFERENCES users(id)
);


-- =====================
-- Files Table (Admin uploads)
-- =====================
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    upload_admin INTEGER NOT NULL,
    upload_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    format TEXT,
    size INTEGER,
    path TEXT,
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending','indexed','failed')),
    error_message TEXT,
    version INTEGER DEFAULT 1,
    FOREIGN KEY(upload_admin) REFERENCES users(id)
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
    FOREIGN KEY(file_id) REFERENCES files(id),
    UNIQUE(file_id, chunk_index)
);

-- =====================
-- Conversations Table
-- =====================
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,             -- links to users.id
    title TEXT DEFAULT 'New Conversation',-- user-defined or default title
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
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(conversation_id) REFERENCES conversations(id)
);

-- =====================
-- Question ↔ Chunk Link (for source tracking)
-- =====================
CREATE TABLE IF NOT EXISTS question_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL,
    chunk_id INTEGER NOT NULL,
    snippet TEXT,  -- optional short excerpt for reference display
    FOREIGN KEY(question_id) REFERENCES questions(id),
    FOREIGN KEY(chunk_id) REFERENCES chunks(id),
    UNIQUE(question_id, chunk_id)
);
