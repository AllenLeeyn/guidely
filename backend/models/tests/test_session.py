import pytest
from datetime import datetime, timedelta, timezone
from models.db import DatabaseManager
from models.session import SessionBase

@pytest.fixture
def db_manager(tmp_path):
    # Create a temporary SQLite DB
    db_file = tmp_path / "test.db"
    schema_file = tmp_path / "schema.sql"

    # Minimal schema for sessions table
    schema_file.write_text("""
        CREATE TABLE sessions (
            id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            is_valid BOOLEAN DEFAULT 1,
            expires_at TIMESTAMP,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_activity TIMESTAMP
        );
    """, encoding="utf-8")

    # Initialize DatabaseManager with temporary DB
    manager = DatabaseManager(db_path=str(db_file), schema_path=str(schema_file))
    return manager


def test_insert_and_select_session(db_manager):
    session = SessionBase(user_id=1, id="sess1")
    inserted = db_manager.sessionDB.insert_session(session)

    # Check insertion
    assert inserted.id == "sess1"
    assert inserted.user_id == 1
    assert inserted.is_valid is True

    # Fetch session by ID
    fetched = db_manager.sessionDB.select_session_by_id("sess1")
    assert fetched.id == "sess1"


def test_validate_session(db_manager):
    # Insert a valid session
    session = SessionBase(user_id=2, id="sess2",
                          expires_at=datetime.now(timezone.utc) + timedelta(hours=1))
    inserted = db_manager.sessionDB.insert_session(session)
    assert db_manager.sessionDB.validate_session(inserted) is True

    # Insert an expired session
    expired_session = SessionBase(user_id=2, id="sess3",
                                  expires_at=datetime.now(timezone.utc) - timedelta(hours=1))
    expired = db_manager.sessionDB.insert_session(expired_session)
    assert db_manager.sessionDB.validate_session(expired) is False


def test_update_last_activity(db_manager):
    session = SessionBase(user_id=3, id="sess4")
    inserted = db_manager.sessionDB.insert_session(session)

    # Update last activity
    db_manager.sessionDB.update_last_activity("sess4")
    updated = db_manager.sessionDB.select_session_by_id("sess4")
    assert updated.last_activity is not None


def test_invalidate_session(db_manager):
    session = SessionBase(user_id=4, id="sess5")
    db_manager.sessionDB.insert_session(session)

    # Invalidate session
    result = db_manager.sessionDB.invalidate_session("sess5")
    assert result is True

    # Confirm invalidation
    invalidated = db_manager.sessionDB.select_session_by_id("sess5")
    assert invalidated.is_valid is False


def test_select_sessions_for_user(db_manager):
    # Insert multiple sessions
    for i in range(3):
        s = SessionBase(user_id=5, id=f"s{i}")
        db_manager.sessionDB.insert_session(s)

    sessions = db_manager.sessionDB.select_sessions_for_user(5)
    assert len(sessions) == 3
    assert all(s.user_id == 5 for s in sessions)
