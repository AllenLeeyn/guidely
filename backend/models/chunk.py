from pydantic import BaseModel
from typing import Optional, List
from models.utils import pydantic_from_row, db_transaction, db_read

import sqlite3
import hashlib

# --------------------------
# Pydantic models
# --------------------------
class ChunkBase(BaseModel):
    file_id: int
    chunk_index: int
    text: str
    size: Optional[int] = None
    page: Optional[int] = None
    header: Optional[str] = None
    paragraph_index: Optional[int] = None


class Chunk(ChunkBase):
    id: int

# --------------------------
# DB Manager
# --------------------------
class ChunkDB:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    # ---------- Create / Insert ----------
    @db_transaction
    def insert_chunk(self, chunk: ChunkBase) -> Chunk:
        # Compute content hash
        content_hash = hashlib.sha256(chunk.text.encode("utf-8")).hexdigest()
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM chunks WHERE content_hash=?", (content_hash,))
        existing = cursor.fetchone()
        if existing:
            return pydantic_from_row(Chunk, existing)

        cursor.execute(
            """
            INSERT INTO chunks 
                (file_id, chunk_index, text, size, page, header, paragraph_index, content_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                chunk.file_id,
                chunk.chunk_index,
                chunk.text,
                chunk.size,
                chunk.page,
                chunk.header,
                chunk.paragraph_index,
                content_hash,
            ),
        )
        chunk_id = cursor.lastrowid
        return self.select_chunk_by_id(chunk_id)

    @db_transaction
    def insert_chunks(self, chunks: List[ChunkBase]) -> List[Chunk]:
        cursor = self.conn.cursor()
        inserted_chunks = []

        for c in chunks:
            content_hash = hashlib.sha256(c.text.encode("utf-8")).hexdigest()

            # Try to insert, skip duplicates gracefully
            cursor.execute(
                """
                INSERT OR IGNORE INTO chunks
                    (file_id, chunk_index, text, size, page, header, paragraph_index, content_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    c.file_id,
                    c.chunk_index,
                    c.text,
                    c.size,
                    c.page,
                    c.header,
                    c.paragraph_index,
                    content_hash,
                ),
            )

            # If this was a duplicate, fetch the existing record
            if cursor.lastrowid == 0:
                cursor.execute(
                    "SELECT * FROM chunks WHERE content_hash=?",
                    (content_hash,),
                )
                existing = cursor.fetchone()
                if existing:
                    inserted_chunks.append(pydantic_from_row(Chunk, existing))
            else:
                inserted_chunks.append(self.select_chunk_by_id(cursor.lastrowid))

        return inserted_chunks

    # ---------- Read / Select ----------
    @db_read
    def select_chunk_by_id(self, chunk_id: int) -> Optional[Chunk]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM chunks WHERE id=?", (chunk_id,))
        row = cursor.fetchone()
        return pydantic_from_row(Chunk, row) if row else None

    @db_read
    def select_chunks_by_file(self, file_id: int) -> List[Chunk]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM chunks WHERE file_id=? ORDER BY chunk_index", (file_id,))
        rows = cursor.fetchall()
        return [pydantic_from_row(Chunk, row) for row in rows]
    
    @db_read
    def select_chunk_by_file_and_index(self, file_id: int, chunk_index: int) -> Optional[Chunk]:
        target_file_id = int(file_id)
        target_chunk_index = int(chunk_index)
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM chunks WHERE file_id=? AND chunk_index=?", 
            (target_file_id, target_chunk_index)
        )
        
        row = cursor.fetchone()
        return pydantic_from_row(Chunk, row) if row else None

    # ---------- Update ----------
    @db_transaction
    def update_chunk_text(self, chunk_id: int, text: str) -> bool:
        new_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cursor = self.conn.cursor()

        # Check if another chunk already has this content hash
        cursor.execute(
            "SELECT id FROM chunks WHERE content_hash=? AND id != ?",
            (new_hash, chunk_id)
        )
        if cursor.fetchone():
            # Duplicate content, cannot update
            return False

        cursor.execute(
            "UPDATE chunks SET text=?, content_hash=? WHERE id=?",
            (text, new_hash, chunk_id)
        )
        return cursor.rowcount > 0

    @db_transaction
    def update_chunk_metadata(self, chunk: Chunk) -> bool:
        cursor = self.conn.cursor()
        cursor.execute(
            """
            UPDATE chunks
            SET chunk_index=?, size=?, page=?, header=?, paragraph_index=?
            WHERE id=?
            """,
            (
                chunk.chunk_index,
                chunk.size,
                chunk.page,
                chunk.header,
                chunk.paragraph_index,
                chunk.id,
            )
        )
        return cursor.rowcount > 0
    
    # ---------- Delete ----------
    @db_transaction
    def delete_chunk(self, chunk_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM chunks WHERE id=?", (chunk_id,))
        return cursor.rowcount > 0

    @db_transaction
    def delete_chunks_by_file_id(self, file_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM chunks WHERE file_id=?", (file_id,))
        return cursor.rowcount > 0

    @db_read
    def count_chunks(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) FROM chunks").fetchone()
        return row[0] if row else 0