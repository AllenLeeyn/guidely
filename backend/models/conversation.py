from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from models.utils import pydantic_from_row

import sqlite3

# --------------------------
# Pydantic models
# --------------------------
class ConversationBase(BaseModel):
    user_id: int
    title: Optional[str] = "New Conversation"
    last_activity: Optional[datetime] = None


class ConversationCreate(ConversationBase):
    pass


class Conversation(ConversationBase):
    id: int
    started_at: datetime


# --------------------------
# DB Manager
# --------------------------
class ConversationDB:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    # ---------- Create / Insert ----------
    def insert_conversation(self, conversation: ConversationCreate) -> Conversation:
        cursor = self.conn.cursor()
        cursor.execute(
            """
            INSERT INTO conversations (user_id, title, last_activity, started_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                conversation.user_id,
                conversation.title,
                conversation.last_activity,
            ),
        )
        self.conn.commit()
        conversation_id = cursor.lastrowid
        return self.select_conversation_by_id(conversation_id)

    # ---------- Read / Select ----------
    def select_conversation_by_id(self, conversation_id: int) -> Optional[Conversation]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,))
        row = cursor.fetchone()
        if row:
            return pydantic_from_row(Conversation, row)
        return None

    def select_conversations_by_user(self, user_id: int) -> List[Conversation]:
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM conversations WHERE user_id=? ORDER BY last_activity DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        return [pydantic_from_row(Conversation, row) for row in rows]

    # ---------- Update ----------
    def update_conversation_title(self, conversation_id: int, title: str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE conversations SET title=? WHERE id=?",
            (title, conversation_id)
        )
        self.conn.commit()
        return cursor.rowcount > 0

    def update_conversation_last_activity(self, conversation_id: int, last_activity: datetime) -> bool:
        # Convert datetime to ISO 8601 string
        last_activity_iso = last_activity.isoformat()

        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE conversations SET last_activity=? WHERE id=?",
            (last_activity_iso, conversation_id)
        )
        self.conn.commit()
        return cursor.rowcount > 0

    # ---------- Delete ----------
    def delete_conversation(self, conversation_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM conversations WHERE id=?", (conversation_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def count_conversations(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) FROM conversations").fetchone()
        return row[0] if row else 0