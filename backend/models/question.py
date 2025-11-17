from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime
from models.utils import pydantic_from_row

import re
import sqlite3
import hashlib

# --------------------------
# Base Question Models
# --------------------------
class QuestionBase(BaseModel):
    conversation_id: int
    question: str
    answer: str


class QuestionCreate(QuestionBase):
    pass


class Question(QuestionBase):
    id: int
    vector_id: Optional[str] = None
    content_hash: str
    created_at: datetime


# --------------------------
# Question Chunk Models
# --------------------------
class QuestionChunkBase(BaseModel):
    question_id: int
    chunk_id: int
    snippet: Optional[str] = None


class QuestionChunk(QuestionChunkBase):
    id: int


# --------------------------
# Nested Question with Chunks
# --------------------------
class QuestionWithChunks(Question):
    chunks: List[QuestionChunk] = []


# --------------------------
# QuestionDB
# --------------------------
class QuestionDB:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    # ---------- Create / Insert ----------
    def insert_question(self, question: QuestionCreate, vector_id: Optional[str] = None) -> Question:
        content_hash = hashlib.sha256(question.question.encode("utf-8")).hexdigest()
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM questions WHERE content_hash=?", (content_hash,))
        row = cursor.fetchone()
        if row:
            return pydantic_from_row(Question, row)

        cursor.execute(
            """
            INSERT INTO questions (conversation_id, question, answer, vector_id, content_hash)
            VALUES (?, ?, ?, ?, ?)
            """,
            (question.conversation_id, question.question, question.answer, vector_id, content_hash)
        )
        self.conn.commit()
        question_id = cursor.lastrowid
        return self.select_question_by_id(question_id)

    def insert_question_chunks(self, chunks: List[QuestionChunkBase]) -> List[QuestionChunk]:
        cursor = self.conn.cursor()
        values = [(c.question_id, c.chunk_id, c.snippet) for c in chunks]
        cursor.executemany(
            """
            INSERT OR IGNORE INTO question_chunks (question_id, chunk_id, snippet)
            VALUES (?, ?, ?)
            """,
            values
        )
        self.conn.commit()

        # Return inserted chunks
        inserted_chunks = []
        for c in chunks:
            cursor.execute(
                "SELECT * FROM question_chunks WHERE question_id=? AND chunk_id=?",
                (c.question_id, c.chunk_id)
            )
            row = cursor.fetchone()
            if row:
                inserted_chunks.append(pydantic_from_row(QuestionChunk, row))
        return inserted_chunks

    # ---------- Read / Select ----------
    def select_question_by_id(self, question_id: int) -> Optional[Question]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM questions WHERE id=?", (question_id,))
        row = cursor.fetchone()
        if row:
            return pydantic_from_row(Question, row)
        return None

    def select_questions_by_conversation(self, conversation_id: int) -> List[Question]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM questions WHERE conversation_id=? ORDER BY created_at", (conversation_id,))
        rows = cursor.fetchall()
        return [pydantic_from_row(Question, row) for row in rows]

    def select_question_with_chunks(self, question_id: int) -> Optional[QuestionWithChunks]:
        question = self.select_question_by_id(question_id)
        if not question:
            return None
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM question_chunks WHERE question_id=?", (question_id,))
        rows = cursor.fetchall()
        chunks = [pydantic_from_row(QuestionChunk,row) for row in rows]
        return QuestionWithChunks(**question.model_dump(), chunks=chunks)
    
    def select_question_by_hash(self, content_hash: str) -> Optional[Question]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM questions WHERE content_hash=?", (content_hash,))
        row = cursor.fetchone()
        if row:
            return pydantic_from_row(Question, row)
        return None
    
    # ---------- Update ----------
    def update_question_answer(self, question_id: int, answer: str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("UPDATE questions SET answer=? WHERE id=?", (answer, question_id))
        self.conn.commit()
        return cursor.rowcount > 0

    # ---------- Delete ----------
    def delete_question_chunks(self, question_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM question_chunks WHERE question_id=?", (question_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def delete_question(self, question_id: int) -> bool:
        """Delete a question and all associated chunks."""
        self.delete_question_chunks(question_id)
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM questions WHERE id=?", (question_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def count_questions(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) FROM questions").fetchone()
        return row[0] if row else 0
    
    def count_references_in_answer(self, answer: str) -> int:
        """Count how many references appear in the answer, e.g., [^1], [^2]"""
        return len(re.findall(r'\[\^(\d+)\]', answer))
    
    def get_relevance_metric(self) -> Dict[str, int]:
        """Calculate relevance metric for questions based on references in the answer"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM questions")
        rows = cursor.fetchall()

        total_questions = len(rows)
        total_with_references = 0
        
        for row in rows:
            question = pydantic_from_row(Question, row)
            if self.count_references_in_answer(question.answer) > 0:
                total_with_references += 1

        relevance_percentage = (total_with_references / total_questions) * 100 if total_questions > 0 else 0

        return {
            "total_questions": total_questions,
            "total_with_references": total_with_references,
            "relevance_percentage": relevance_percentage
        }
    
    
    def calculate_average_answer_time(self) -> float:
        """Calculate the average answer time based on the 'Processed in X seconds' information."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT answer FROM questions WHERE answer != ''")  # Only consider questions with answers
        rows = cursor.fetchall()

        total_time = 0.0
        total_count = 0

        for row in rows:
            answer = row['answer']
            processed_time = extract_processed_time(answer)
            if processed_time > 0:  # Only consider answers that have a valid time
                total_time += processed_time
                total_count += 1

        # Calculate the average time in seconds
        average_time = total_time / total_count if total_count > 0 else 0.0
        return average_time
    
def extract_processed_time(answer: str) -> float:
    """Extract the processed time in seconds from the answer string."""
    # Match the pattern '[Processed in X.XXX seconds]'
    match = re.search(r"\[Processed in (\d+\.\d+) seconds\]", answer)
    if match:
        return float(match.group(1))
    return 0.0  # Return 0 if no processed time is found