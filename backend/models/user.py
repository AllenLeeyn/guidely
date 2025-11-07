from typing import Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext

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

    def insert_user(self, user: UserCreate) -> User:
        print("Original password:", repr(user.password))  # show original password
        hashed_password = hash_password(user.password)
        print("Hashed password:", hashed_password)  # show hashed password
        
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, user_type) VALUES (?, ?, ?, ?)",
            (user.username, user.email, hashed_password, user.user_type),
        )
        self.conn.commit()
        user_id = cursor.lastrowid
        return self.select_user_by_id(user_id)

    def select_user_by_id(self, user_id: int) -> Optional[User]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id=?", (user_id,))
        row = cursor.fetchone()
        return User(**dict(row)) if row else None

    def update_last_login(self, user_id: int) -> None:
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?",
            (user_id,)
        )
        self.conn.commit()

    def validate_user(self, username: str, password: str) -> Optional[User]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        row = cursor.fetchone()
        if not row:
            return None

        user_dict = dict(row)
        if pwd_context.verify(password, user_dict["password_hash"]):
            return User(**user_dict)
        return None

