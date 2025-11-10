# utils.py
from datetime import datetime, timezone
from fastapi import Cookie, Depends
from models.db import DatabaseManager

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