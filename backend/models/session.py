from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel
from models.utils import pydantic_from_row, db_transaction, db_read

import sqlite3

# --------------------------
# Pydantic models
# --------------------------
class SessionBase(BaseModel):
    user_id: int
    id: str
    is_valid: bool = True
    expires_at: Optional[datetime] = None


class Session(SessionBase):
    started_at: datetime
    last_activity: Optional[datetime]


# --------------------------
# DB Manager
# --------------------------
class SessionDB:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    @db_transaction
    def insert_session(self, session: SessionBase) -> Session:
        cursor = self.conn.cursor()
        expires_at_str = (
            session.expires_at.isoformat() if session.expires_at else None
        )
        cursor.execute(
            """
            INSERT INTO sessions (id, user_id, is_valid, expires_at, started_at, last_activity)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """,
            (session.id, session.user_id, int(session.is_valid), expires_at_str),
        )
        return self.select_session_by_id(session.id)

    @db_read
    def select_session_by_id(self, session_id: str) -> Optional[Session]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE id=?", (session_id,))
        row = cursor.fetchone()
        return pydantic_from_row(Session, row) if row else None
    
    def validate_session(self, session: Session) -> bool:
        if not session.is_valid:
            return False
        if session.expires_at and session.expires_at < datetime.now(timezone.utc):
            return False
        return True
    
    @db_read
    def select_user_last_session(self, user_id: int) -> Optional[Session]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM sessions WHERE user_id = ? ORDER BY started_at DESC LIMIT 1",
            (user_id,)
        )
        row = cursor.fetchone()
        return pydantic_from_row(Session, row) if row else None

    @db_transaction
    def update_last_activity(self, session_id: str) -> None:
        cursor = self.conn.cursor()
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute(
            "UPDATE sessions SET last_activity=? WHERE id=?", (now, session_id)
        )

    @db_transaction
    def invalidate_session(self, session_id: str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE sessions SET is_valid=0 WHERE id=? AND is_valid=1", (session_id,)
        )
        return cursor.rowcount > 0

    @db_read
    def select_sessions_for_user(self, user_id: int) -> List[Session]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE user_id=?", (user_id,))
        rows = cursor.fetchall()
        return [pydantic_from_row(Session, row) for row in rows]

