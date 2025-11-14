# utils.py
from datetime import datetime, timezone
from fastapi import Cookie, Depends, HTTPException, Path
import re
import html

from models.db import DatabaseManager
from models.file import FileCreate

def get_current_user_optional(
    session_token: str = Cookie(None),
    db: DatabaseManager = Depends(DatabaseManager.get)
):
    """
    Return the user associated with a session token, or None if invalid/expired/missing.
    If the session is expired, mark it as invalid.
    """
    if not session_token:
        return None

    session = db.sessionDB.select_session_by_id(session_token)  # Use method to fetch by token
    if not session or not session.is_valid:
        return None

    now = datetime.now(timezone.utc)
    if session.expires_at < now:
        # Invalidate expired session
        db.sessionDB.invalidate_session(session.id)
        return None

    user = db.userDB.select_user_by_id(session.user_id)
    return user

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