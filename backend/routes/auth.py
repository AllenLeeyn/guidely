from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel
from datetime import datetime, timezone
import secrets
from typing import Dict
from models.db import DatabaseManager
from models.session import SessionBase
from models.user import UserCreate, User
from routes.utils import get_current_user, get_current_user_optional, sanitize_input, require_admin

router = APIRouter(prefix="/api/auth", tags=["auth"])

# ----------------------------
# Pydantic Schemas
# ----------------------------
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    user_id: int
    username: str
    email: str
    user_type: str


# ----------------------------
# Login Route
# ----------------------------
@router.post("/login", response_model=LoginResponse)
def login(
    data: LoginRequest,
    response: Response,
    db: DatabaseManager = Depends(DatabaseManager.get),
    current_user: User = Depends(get_current_user_optional)  # check session first
):
    """
    Authenticate user and return a session token.
    If a valid session exists, reuse it.
    """
    if current_user:
        return LoginResponse(
            user_id=current_user.id,
            username=current_user.username,
            email=current_user.email,
            user_type=current_user.user_type
        )

    # Sanitize username
    username = sanitize_input(data.username)

    try:
        user = db.userDB.validate_user(username, data.password)
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

        # Invalidate last session if exists
        last_session = db.sessionDB.select_user_last_session(user.id)
        if last_session and last_session.is_valid:
            db.sessionDB.invalidate_session(last_session.id)

        # Create new session token
        session_token = secrets.token_hex(32)
        expires_at = datetime.now(timezone.utc) + timedelta(days=1)
        session = SessionBase(
            id=session_token,
            user_id=user.id,
            is_valid=True,
            expires_at=expires_at,
        )
        db.sessionDB.insert_session(session)

    except HTTPException:
        raise
    except Exception as e:
        print(f"Database error during login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="An internal server error occurred during authentication."
        )
    
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=86400,
    )

    return LoginResponse(
        user_id=user.id,
        username=user.username,
        email=user.email,
        user_type=user.user_type
    )

# ----------------------------
# Logout Route
# ----------------------------
@router.post("/logout")
def logout(
    response: Response,
    db: DatabaseManager = Depends(DatabaseManager.get),
    session_token: str = Cookie(None)
):
    """
    Invalidate a session token (logout the user).
    """
    if not session_token:
        raise HTTPException(status_code=400, detail="No session cookie found")
    
    response.delete_cookie("session_token")

    try:
        success = db.sessionDB.invalidate_session(session_token)
    except Exception as e:
        print(f"Database error during logout: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="An internal server error occurred while finalizing logout."
        )

    if not success:
        raise HTTPException(status_code=404, detail="Session not found or already invalidated")
    return {"message": "Logged out successfully"}

# ----------------------------
# Check Session
# ----------------------------
@router.get("/check", response_model=LoginResponse)
def check_session(current_user = Depends(get_current_user)):
    return LoginResponse(
        user_id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        user_type=current_user.user_type
    )

# ----------------------------
# Metrics Route
# ----------------------------
class RelevanceMetrics(BaseModel):
    total_questions: int
    total_with_references: int
    relevance_percentage: float

class MetricsCounts(BaseModel):
    users: int
    files: int
    chunks: int
    questions: int
    conversations: int

class MetricsResponse(BaseModel):
    timestamp: str
    counts: MetricsCounts
    relevance: RelevanceMetrics
    average_answer_time_seconds: float

@router.get("/metrics", response_model=MetricsResponse)
def metrics(
    db: DatabaseManager = Depends(DatabaseManager.get),
    current_user: User = Depends(get_current_user)
) -> Dict[str, dict]:
    require_admin(current_user)

    try:
        relevance_metric = db.questionDB.get_relevance_metric()
        average_answer_time = db.questionDB.calculate_average_answer_time()

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "counts": {
                "users": db.userDB.count_users(),
                "files": db.fileDB.count_files(),
                "chunks": db.chunkDB.count_chunks(),
                "questions": db.questionDB.count_questions(),
                "conversations": db.conversationDB.count_conversations()
            },
            "relevance": {
                "total_questions": relevance_metric["total_questions"],
                "total_with_references": relevance_metric["total_with_references"],
                "relevance_percentage": relevance_metric["relevance_percentage"]
            },
            "average_answer_time_seconds": average_answer_time 
        }
    except Exception as e:
        print(f"Database error during metrics retrieval: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="An internal server error occurred while retrieving metrics."
        )

# ----------------------------
# Signup Route (default user_type='user')
# ----------------------------
class SignupRequest(BaseModel):
    username: str
    email: str
    password: str


@router.post("/signup", response_model=LoginResponse)
def signup(
    data: SignupRequest,
    response: Response,
    db: DatabaseManager = Depends(DatabaseManager.get)
):
    """
    Create a new user account (user_type='user') and log them in immediately.
    """
    # Sanitize username and email
    username = sanitize_input(data.username)
    email = sanitize_input(data.email)
    
    try:
        if db.userDB.select_user_by_username_or_email(username, email):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username/email exists")

        # Insert new user (force user_type='user')
        user_create = UserCreate(
            username=username,
            email=email,
            password=data.password,
            user_type="user"  # default user type
        )
        user = db.userDB.insert_user(user_create)

        # Create session token
        session_token = secrets.token_hex(32)
        expires_at = datetime.now(timezone.utc) + timedelta(days=1)
        session = SessionBase(
            id=session_token,
            user_id=user.id,
            is_valid=True,
            expires_at=expires_at
        )
        db.sessionDB.insert_session(session)

    except HTTPException:
        raise
    except Exception as e:
        print(f"Database error during signup: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="An internal server error occurred while creating the account."
        )
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=86400,
    )

    return LoginResponse(
        user_id=user.id,
        username=user.username,
        email=user.email,
        user_type=user.user_type
    )
