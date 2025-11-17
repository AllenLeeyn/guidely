# utils.py
from datetime import datetime, timezone
from fastapi import Cookie, Depends, HTTPException, Path
import re
import html

from models.db import DatabaseManager
from models.user import User
from models.file import FileCreate
from models.chunk import ChunkBase

def _get_user_from_session(
    session_token: str | None,
    db: DatabaseManager,
    optional: bool = False
) -> User | None:
    """
    Helper to fetch a user from a session token.
    
    - If optional=True: return None if no session or invalid/expired.
    - If optional=False: raise 401 if session missing/invalid/expired.
    """
    if not session_token:
        if optional:
            return None
        raise HTTPException(status_code=401, detail="Not authenticated")

    session = db.sessionDB.select_session_by_id(session_token)
    if not session or not session.is_valid:
        if optional:
            return None
        raise HTTPException(status_code=401, detail="Invalid session")

    now = datetime.now(timezone.utc)
    if session.expires_at < now:
        db.sessionDB.invalidate_session(session.id)
        if optional:
            return None
        raise HTTPException(status_code=401, detail="Session expired")

    user = db.userDB.select_user_by_id(session.user_id)
    if not user:
        if optional:
            return None
        raise HTTPException(status_code=401, detail="User not found")

    return user

def get_current_user(
    session_token: str = Cookie(None),
    db: DatabaseManager = Depends(DatabaseManager.get)
) -> User:
    return _get_user_from_session(session_token, db, optional=False)

def get_current_user_optional(
    session_token: str = Cookie(None),
    db: DatabaseManager = Depends(DatabaseManager.get)
) -> User | None:
    return _get_user_from_session(session_token, db, optional=True)

def sanitize_input(value: str) -> str:
    """
    Sanitize a user-provided string to prevent XSS and HTML/script abuse.
    - Escapes HTML entities (e.g., <, >, &)
    - Removes <script> tags and JavaScript event handlers
    - Trims whitespace
    """

    if not isinstance(value, str):
        return value  # leave non-strings untouched

    sanitized = html.escape(value, quote=True)
    sanitized = re.sub(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", "", sanitized, flags=re.IGNORECASE | re.DOTALL)
    sanitized = re.sub(r'on\w+\s*=\s*["\'][^"\']*["\']', '', sanitized, flags=re.IGNORECASE)
    sanitized = sanitized.strip()

    return sanitized

def require_admin(current_user):
    """
    Raise HTTPException if user is not logged in or not an admin.
    """
    if not current_user:
        raise HTTPException(status_code=401, detail="Login required")
    if current_user.user_type != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: Admins only")
    return current_user


def get_file_or_404(
    file_id: int = Path(..., description="ID of the file"),
    db: DatabaseManager = Depends(DatabaseManager.get)
) -> FileCreate:
    """
    Fetch file metadata by ID or raise 404.
    """
    file_record = db.fileDB.select_file_by_id(file_id)
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")
    return file_record

def build_chunk_reference_snippet(chunk: ChunkBase, db: DatabaseManager, distance: float) -> str:
    """
    Build a human-readable snippet that includes:
    - filename
    - header path
    - page number
    - distance from FAISS
    """
    file_record = db.fileDB.select_file_by_id(chunk.file_id)
    filename = file_record.filename if file_record else "unknown_file"

    header_str = chunk.header or ""
    page_str = f"Page {chunk.page}" if chunk.page else ""

    return f"{filename} | {header_str} | {page_str} | distance={distance:.4f}"
