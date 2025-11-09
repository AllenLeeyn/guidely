# models/tests/test_conversation.py
import pytest
import sqlite3
from datetime import datetime, timedelta, timezone
from models.conversation import ConversationDB, ConversationCreate

# --------------------------
# Fixtures
# --------------------------
@pytest.fixture
def conn():
    connection = sqlite3.connect(":memory:")
    cursor = connection.cursor()
    # Create users table (needed for FK)
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL
        )
    """)
    # Insert a test user
    cursor.execute("INSERT INTO users (username) VALUES (?)", ("testuser",))
    # Create conversations table
    cursor.execute("""
        CREATE TABLE conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT DEFAULT 'New Conversation',
            started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_activity DATETIME,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    connection.commit()
    yield connection
    connection.close()


@pytest.fixture
def convo_db(conn):
    return ConversationDB(conn)


# --------------------------
# Tests
# --------------------------
def test_insert_and_select_conversation(convo_db):
    convo_create = ConversationCreate(user_id=1, title="Test Conversation")
    convo = convo_db.insert_conversation(convo_create)
    
    assert convo.id is not None
    assert convo.user_id == 1
    assert convo.title == "Test Conversation"
    assert isinstance(convo.started_at, datetime)
    
    fetched = convo_db.select_conversation_by_id(convo.id)
    assert fetched.id == convo.id
    assert fetched.title == "Test Conversation"


def test_select_conversations_by_user(convo_db):
    # Insert multiple conversations
    convo1 = convo_db.insert_conversation(ConversationCreate(user_id=1, title="First"))
    convo2 = convo_db.insert_conversation(ConversationCreate(user_id=1, title="Second"))
    
    convos = convo_db.select_conversations_by_user(1)
    assert len(convos) == 2
    titles = [c.title for c in convos]
    assert "First" in titles and "Second" in titles


def test_update_conversation_title(convo_db):
    convo = convo_db.insert_conversation(ConversationCreate(user_id=1, title="Old Title"))
    success = convo_db.update_conversation_title(convo.id, "New Title")
    assert success
    
    updated = convo_db.select_conversation_by_id(convo.id)
    assert updated.title == "New Title"


def test_update_conversation_last_activity(convo_db):
    convo = convo_db.insert_conversation(ConversationCreate(user_id=1))
    new_time = datetime.now(timezone.utc) + timedelta(hours=1)
    
    success = convo_db.update_conversation_last_activity(convo.id, new_time)
    assert success
    
    updated = convo_db.select_conversation_by_id(convo.id)
    # SQLite stores datetime as string, so we convert back
    assert updated.last_activity == new_time


def test_delete_conversation(convo_db):
    convo = convo_db.insert_conversation(ConversationCreate(user_id=1))
    success = convo_db.delete_conversation(convo.id)
    assert success
    
    deleted = convo_db.select_conversation_by_id(convo.id)
    assert deleted is None
