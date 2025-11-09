import pytest
import sqlite3
from datetime import datetime
from models.question import QuestionDB, QuestionCreate, QuestionChunkBase

# --------------------------
# Test Fixtures
# --------------------------
@pytest.fixture
def conn():
    # In-memory SQLite DB for testing
    connection = sqlite3.connect(":memory:")
    connection.execute("""
        CREATE TABLE questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            vector_id TEXT,
            content_hash TEXT UNIQUE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    connection.execute("""
        CREATE TABLE question_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER NOT NULL,
            chunk_id INTEGER NOT NULL,
            snippet TEXT,
            UNIQUE(question_id, chunk_id)
        )
    """)
    yield connection
    connection.close()


@pytest.fixture
def question_db(conn):
    return QuestionDB(conn)


# --------------------------
# Tests
# --------------------------
def test_insert_and_select_question(question_db):
    q_create = QuestionCreate(conversation_id=1, question="What is AI?", answer="Artificial Intelligence")
    q = question_db.insert_question(q_create)
    
    assert q.id is not None
    assert q.question == "What is AI?"
    
    selected = question_db.select_question_by_id(q.id)
    assert selected.id == q.id
    assert selected.answer == "Artificial Intelligence"


def test_select_questions_by_conversation(question_db):
    q1 = question_db.insert_question(QuestionCreate(conversation_id=1, question="Q1?", answer="A1"))
    q2 = question_db.insert_question(QuestionCreate(conversation_id=1, question="Q2?", answer="A2"))
    
    questions = question_db.select_questions_by_conversation(1)
    assert len(questions) == 2
    assert questions[0].question == "Q1?"
    assert questions[1].question == "Q2?"


def test_insert_and_select_question_chunks(question_db):
    q = question_db.insert_question(QuestionCreate(conversation_id=1, question="Q?", answer="A"))
    
    chunks = [
        QuestionChunkBase(question_id=q.id, chunk_id=0, snippet="chunk0"),
        QuestionChunkBase(question_id=q.id, chunk_id=1, snippet="chunk1"),
    ]
    inserted_chunks = question_db.insert_question_chunks(chunks)
    
    assert len(inserted_chunks) == 2
    question_with_chunks = question_db.select_question_with_chunks(q.id)
    assert len(question_with_chunks.chunks) == 2
    assert question_with_chunks.chunks[0].snippet == "chunk0"


def test_update_question_answer(question_db):
    q = question_db.insert_question(QuestionCreate(conversation_id=1, question="Q?", answer="A"))
    
    success = question_db.update_question_answer(q.id, "New Answer")
    assert success
    
    updated = question_db.select_question_by_id(q.id)
    assert updated.answer == "New Answer"


def test_delete_question_and_chunks(question_db):
    q = question_db.insert_question(QuestionCreate(conversation_id=1, question="Q?", answer="A"))
    chunks = [
        QuestionChunkBase(question_id=q.id, chunk_id=0, snippet="chunk0"),
    ]
    question_db.insert_question_chunks(chunks)
    
    success = question_db.delete_question(q.id)
    assert success
    
    assert question_db.select_question_by_id(q.id) is None
    assert question_db.select_question_with_chunks(q.id) is None
