from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from models.chunk import Chunk
from models.utils import pydantic_from_row, db_transaction, db_read

import sqlite3

# --------------------------
# Pydantic models
# --------------------------
class FileBase(BaseModel):
    filename: str
    user_id: int
    format: Optional[str] = None
    size: Optional[int] = None
    status: str = 'pending'
    error_message: Optional[str] = None
    version: int = 1
    is_valid: bool = True 


class FileCreate(FileBase):
    pass


class File(FileBase):
    id: int
    upload_date: datetime


class FileWithChunks(File):
    chunks: List[Chunk] = []


# --------------------------
# DB Manager
# --------------------------
class FileDB:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    # ---------- Create / Insert ----------
    @db_transaction
    def insert_file(self, file: FileCreate, path: str) -> File:
        cursor = self.conn.cursor()
        cursor.execute(
            """
            INSERT INTO files (filename, user_id, format, size, status, error_message, version, is_valid, path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                file.filename,
                file.user_id,
                file.format,
                file.size,
                file.status,
                file.error_message,
                file.version,
                file.is_valid,
                path
            ),
        )
        file_id = cursor.lastrowid
        return self.select_file_by_id(file_id)

    # ---------- Read / Select ----------
    @db_read
    def select_files(self, user_id: int = None, status: str = None) -> List[File]:
        """
        Select files optionally filtered by user_id and/or status.
        If no filters are provided, returns all files.
        """
        cursor = self.conn.cursor()
        query = "SELECT * FROM files"
        params = []

        conditions = []
        if user_id is not None:
            conditions.append("user_id = ?")
            params.append(user_id)
        if status is not None:
            conditions.append("status = ?")
            params.append(status)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [pydantic_from_row(File, row) for row in rows]

    @db_read
    def select_file_by_id(self, file_id: int) -> Optional[File]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM files WHERE id=?", (file_id,))
        row = cursor.fetchone()
        if row:
            return pydantic_from_row(File, row)
        return None

    @db_read
    def select_files_by_user(self, user_id: int) -> List[File]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM files WHERE user_id=?", (user_id,))
        rows = cursor.fetchall()
        return [pydantic_from_row(File, row) for row in rows]
    
    @db_read
    def select_file_by_filename(self, filename: str) -> Optional[File]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM files WHERE filename=?", (filename,))
        row = cursor.fetchone()
        if row:
            return pydantic_from_row(File, row)
        return None
    
    @db_read
    def select_files_by_status(self, status: str) -> List[File]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM files WHERE status=?", (status,))
        rows = cursor.fetchall()
        return [pydantic_from_row(File, row) for row in rows]

    @db_read
    def select_file_with_chunks(self, file_id: int) -> Optional[FileWithChunks]:
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT *
            FROM files_chunks
            WHERE file_id = ?
            ORDER BY chunk_index
            """,
            (file_id,),
        )
        rows = cursor.fetchall()
        if not rows:
            return None

        # Base file info
        first_row = dict(rows[0])
        file_data = {
            "id": first_row["file_id"],
            "filename": first_row["filename"],
            "user_id": first_row["user_id"],
            "upload_date": datetime.strptime(first_row['upload_date'], "%Y-%m-%d %H:%M:%S"),
            "status": first_row["file_status"],
            "format": None,          # Optional, could be queried separately if needed
            "size": None,            # Optional
            "error_message": None,   # Optional
            "version": first_row.get("version", 1),
            "is_valid": bool(first_row.get("is_valid", 1))
        }

        file_with_chunks = FileWithChunks(**file_data)

        # Build chunks
        for row in rows:
            chunk = Chunk(
                id=row["chunk_id"],
                file_id=row["file_id"],
                chunk_index=row["chunk_index"],
                text=row["chunk_text"],
                size=row["chunk_size"],
                page=row["page"],
                header=row["header"],
                paragraph_index=row["paragraph_index"],
            )
            file_with_chunks.chunks.append(chunk)

        return file_with_chunks

    # ---------- Update ----------
    @db_transaction
    def update_file_status(self, file_id: int, status: str, error_message: Optional[str] = None) -> bool:
        cursor = self.conn.cursor()
        if error_message is not None:
            cursor.execute(
                "UPDATE files SET status=?, error_message=? WHERE id=?",
                (status, error_message, file_id),
            )
        else:
            cursor.execute(
                "UPDATE files SET status=? WHERE id=?", (status, file_id)
            )
        return cursor.rowcount > 0
    
    @db_transaction
    def update_file_validity(self, file_id: int, is_valid: bool) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("UPDATE files SET is_valid=? WHERE id=?", (int(is_valid), file_id))
        return cursor.rowcount > 0

    @db_transaction
    def update_file_metadata(
        self,
        file_id: int,
        version: Optional[int] = None,
        size: Optional[int] = None,
        status: Optional[str] = None,
        error_message: Optional[str] = None
    ) -> bool:
        """
        Update file metadata fields: version, size, status, and error_message.
        Only fields provided (not None) are updated.
        Returns True if the update affected any row.
        """
        cursor = self.conn.cursor()
        updates = []
        values = []

        if version is not None:
            updates.append("version=?")
            values.append(version)
        if size is not None:
            updates.append("size=?")
            values.append(size)
        if status is not None:
            updates.append("status=?")
            values.append(status)
        if error_message is not None:
            updates.append("error_message=?")
            values.append(error_message)

        if not updates:
            return False  # nothing to update

        values.append(file_id)
        query = f"UPDATE files SET {', '.join(updates)} WHERE id=?"
        cursor.execute(query, values)
        return cursor.rowcount > 0
    
    @db_read
    def count_files(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) FROM files").fetchone()
        return row[0] if row else 0