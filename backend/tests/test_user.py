import pytest
import sqlite3
from pathlib import Path
from models.user import UserCreate
from backend.models.db import DatabaseManager

# --------------------------
# Fixtures
# --------------------------
@pytest.fixture
def db_manager(tmp_path):
    """
    Create a temporary in-memory or file-based DB for testing
    """
    # Create a temporary SQLite file
    db_file = tmp_path / "test.db"
    
    # Create a simple schema file in tmp_path
    schema_file = tmp_path / "schema.sql"
    schema_file.write_text("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            user_type TEXT NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            last_login TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """, encoding="utf-8")
    
    manager = DatabaseManager(db_path=str(db_file), schema_path=str(schema_file))
    yield manager
    manager.close()


@pytest.fixture
def user_db(db_manager):
    return db_manager.userDB

@pytest.fixture
def sample_user():
    return UserCreate(username="alice", email="alice@example.com", password="secret123", user_type="admin")


# --------------------------
# Tests
# --------------------------
def test_insert_and_select_user(user_db, sample_user):
    user = user_db.insert_user(sample_user)
    assert user.id is not None
    assert user.username == sample_user.username

def test_validate_user_success(user_db, sample_user):
    user_db.insert_user(sample_user)
    valid_user = user_db.validate_user("alice", "secret123")
    assert valid_user is not None
    assert valid_user.username == "alice"

def test_validate_user_fail(user_db, sample_user):
    user_db.insert_user(sample_user)
    assert user_db.validate_user("alice", "wrongpassword") is None
    assert user_db.validate_user("bob", "secret123") is None

def test_update_last_login(user_db, sample_user):
    user = user_db.insert_user(sample_user)
    user_db.update_last_login(user.id)
    updated_user = user_db.select_user_by_id(user.id)
    assert updated_user.last_login is not None
