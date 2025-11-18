from typing import Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext

from models.utils import pydantic_from_row, db_transaction, db_read

import sqlite3

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    # Truncate to 72 bytes (UTF-8)
    password_bytes = password.encode("utf-8")
    truncated = password_bytes[:72]
    return pwd_context.hash(truncated)

# --------------------------
# Pydantic models
# --------------------------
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


# --------------------------
# DB Manager
# --------------------------
class UserDB:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    @db_transaction
    def insert_user(self, user: UserCreate) -> User:
        hashed_password = hash_password(user.password)
        
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, user_type) VALUES (?, ?, ?, ?)",
            (user.username, user.email, hashed_password, user.user_type),
        )

        user_id = cursor.lastrowid
        return self.select_user_by_id(user_id)

    @db_read
    def select_user_by_id(self, user_id: int) -> Optional[User]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id=?", (user_id,))
        row = cursor.fetchone()
        return pydantic_from_row(User, row) if row else None
    
    @db_read
    def select_user_by_username_or_email(self, username: str, email: str) -> Optional[User]:
        """
        Fetch a user by username or email. Returns None if not found.
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE username=? OR email=?", 
            (username, email)
        )
        row = cursor.fetchone()
        return pydantic_from_row(User, row) if row else None
    
    @db_transaction
    def update_last_login(self, user_id: int) -> None:
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?",
            (user_id,)
        )

    @db_read
    def validate_user(self, username: str, password: str) -> Optional[User]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        row = cursor.fetchone()
        if not row:
            return None

        user = pydantic_from_row(User, row)
        if pwd_context.verify(password, row["password_hash"]):
            return user
        return None
    
    @db_read
    def count_users(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) FROM users").fetchone()
        return row[0] if row else 0
