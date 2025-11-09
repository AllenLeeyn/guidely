import pytest
from models.chunk import ChunkDB, Chunk, ChunkBase
from models.db import DatabaseManager

# --------------------------
# Fixtures
# --------------------------
@pytest.fixture
def db_manager(tmp_path):
    """
    Create a temporary SQLite DB with schema for testing ChunkDB.
    """
    # Temporary DB file
    db_file = tmp_path / "test.db"

    # Create schema file
    schema_file = tmp_path / "schema.sql"
    schema_file.write_text("""
        CREATE TABLE files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            format TEXT,
            size INTEGER,
            status TEXT DEFAULT 'pending',
            error_message TEXT,
            version INTEGER DEFAULT 1,
            is_valid BOOLEAN DEFAULT 1,
            upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL,
            text TEXT NOT NULL,
            size INTEGER,
            page INTEGER,
            header TEXT,
            paragraph_index INTEGER,
            content_hash TEXT UNIQUE
        );
    """, encoding="utf-8")

    # Initialize DB connection
    manager = DatabaseManager(db_path=str(db_file), schema_path=str(schema_file))
    yield manager
    manager.close()


@pytest.fixture
def chunk_db(db_manager):
    # Clear chunks table before each test
    db_manager.connection.execute("DELETE FROM chunks")
    db_manager.connection.commit()
    return ChunkDB(db_manager.connection)


@pytest.fixture
def sample_file(db_manager):
    cursor = db_manager.connection.cursor()
    cursor.execute("INSERT INTO files (filename, user_id) VALUES (?, ?)", ("test.txt", 1))
    db_manager.connection.commit()
    return cursor.lastrowid


# --------------------------
# Tests
# --------------------------
def test_select_chunk_by_id(chunk_db, sample_file):
    chunk = chunk_db.insert_chunk(ChunkBase(file_id=sample_file, chunk_index=0, text="Hello"))
    fetched = chunk_db.select_chunk_by_id(chunk.id)
    assert fetched.id == chunk.id
    assert fetched.text == "Hello"


def test_update_chunk_text(chunk_db, sample_file):
    chunk = chunk_db.insert_chunk(ChunkBase(file_id=sample_file, chunk_index=0, text="Old text"))
    success = chunk_db.update_chunk_text(chunk.id, "New text")
    updated = chunk_db.select_chunk_by_id(chunk.id)
    assert success is True
    assert updated.text == "New text"


def test_insert_chunk_with_same_hash(chunk_db, sample_file):
    text = "Duplicate content"
    chunk1 = chunk_db.insert_chunk(ChunkBase(file_id=sample_file, chunk_index=0, text=text))
    chunk2 = chunk_db.insert_chunk(ChunkBase(file_id=sample_file, chunk_index=1, text=text))
    # Both insertions should reference the same ID
    assert chunk1.id == chunk2.id


def test_update_chunk_with_same_hash(chunk_db, sample_file):
    chunk1 = chunk_db.insert_chunk(ChunkBase(file_id=sample_file, chunk_index=0, text="Text1"))
    chunk2 = chunk_db.insert_chunk(ChunkBase(file_id=sample_file, chunk_index=1, text="Text2"))

    # Attempt to update chunk2 to have the same text as chunk1 (duplicate hash)
    success = chunk_db.update_chunk_text(chunk2.id, "Text1")
    updated2 = chunk_db.select_chunk_by_id(chunk2.id)

    # Should fail because content_hash must be unique
    assert success is False
    assert updated2.text == "Text2"  # original text remains


def test_delete_chunk(chunk_db, sample_file):
    chunk = chunk_db.insert_chunk(ChunkBase(file_id=sample_file, chunk_index=0, text="To delete"))
    success = chunk_db.delete_chunk(chunk.id)
    assert success is True
    # Should not be found anymore
    assert chunk_db.select_chunk_by_id(chunk.id) is None


def test_delete_chunks_by_file_id(chunk_db, sample_file):
    # Insert multiple chunks
    for i in range(3):
        chunk_db.insert_chunk(ChunkBase(file_id=sample_file, chunk_index=i, text=f"Chunk {i}"))
    success = chunk_db.delete_chunks_by_file_id(sample_file)
    assert success is True
    # Ensure no chunks remain for this file
    chunks = chunk_db.select_chunks_by_file(sample_file)
    assert chunks == []
