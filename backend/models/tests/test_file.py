import pytest
import sqlite3
from datetime import datetime
from models.file import FileDB, FileCreate
from models.chunk import ChunkBase, ChunkDB

# ----------------------------
# Fixtures
# ----------------------------
@pytest.fixture
def db_conn():
    # Use in-memory SQLite database
    conn = sqlite3.connect(":memory:")
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON;")

    # Create tables
    conn.execute("""
    CREATE TABLE files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        user_id INTEGER NOT NULL,
        format TEXT,
        size INTEGER,
        status TEXT,
        error_message TEXT,
        version INTEGER,
        is_valid INTEGER,
        upload_date TEXT DEFAULT (datetime('now'))
    );
    """)
    conn.execute("""
    CREATE TABLE chunks (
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
    """)
    conn.execute("""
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
    """)
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture
def file_db(db_conn):
    return FileDB(db_conn)


@pytest.fixture
def chunk_db(db_conn):
    from models.chunk import ChunkDB
    return ChunkDB(db_conn)


# ----------------------------
# Tests
# ----------------------------
def test_insert_and_select_file(file_db):
    f_create = FileCreate(filename="test.txt", user_id=1)
    file = file_db.insert_file(f_create)
    
    assert file.id is not None
    assert file.filename == "test.txt"
    assert file.status == "pending"

    selected = file_db.select_file_by_id(file.id)
    assert selected.id == file.id
    assert selected.filename == "test.txt"


def test_update_file_status(file_db):
    f_create = FileCreate(filename="status.txt", user_id=2)
    file = file_db.insert_file(f_create)

    updated = file_db.update_file_status(file.id, "completed")
    assert updated is True

    file2 = file_db.select_file_by_id(file.id)
    assert file2.status == "completed"


def test_update_file_validity(file_db):
    f_create = FileCreate(filename="valid.txt", user_id=3)
    file = file_db.insert_file(f_create)

    updated = file_db.update_file_validity(file.id, False)
    assert updated is True

    file2 = file_db.select_file_by_id(file.id)
    assert file2.is_valid is False


def test_select_files_by_user(file_db):
    f1 = file_db.insert_file(FileCreate(filename="a.txt", user_id=10))
    f2 = file_db.insert_file(FileCreate(filename="b.txt", user_id=10))
    f3 = file_db.insert_file(FileCreate(filename="c.txt", user_id=11))

    files_10 = file_db.select_files_by_user(10)
    assert len(files_10) == 2
    filenames = [f.filename for f in files_10]
    assert "a.txt" in filenames
    assert "b.txt" in filenames


def test_file_with_chunks(file_db, chunk_db):
    # Insert file
    file = file_db.insert_file(FileCreate(filename="with_chunks.txt", user_id=1))
    
    # Insert chunks
    c1 = chunk_db.insert_chunk(ChunkBase(file_id=file.id, chunk_index=0, text="chunk1"))
    c2 = chunk_db.insert_chunk(ChunkBase(file_id=file.id, chunk_index=1, text="chunk2"))

    file_with_chunks = file_db.select_file_with_chunks(file.id)
    assert file_with_chunks is not None
    assert len(file_with_chunks.chunks) == 2
    assert file_with_chunks.chunks[0].text == "chunk1"
