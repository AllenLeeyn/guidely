from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from models.db import DatabaseManager
from models.file import File
from models.user import User
from models.conversation import Conversation
from routes.utils import get_current_user
from pydantic import BaseModel

router = APIRouter(prefix="/api/profile", tags=["profile"])

# ----------------------------
# Response Schemas
# ----------------------------
class ProfileResponse(BaseModel):
    username: str
    email: str
    user_type: str
    files: List[File] = []
    conversations: List[Conversation] = []

# ----------------------------
# Profile Route
# ----------------------------
@router.get("", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: DatabaseManager = Depends(DatabaseManager.get)
):
    if not current_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")


    try:
        files: List[File] = db.fileDB.select_files()
        conversations: List[Conversation] = db.conversationDB.select_conversations_by_user(current_user.id)

        profile_data = {
            "username": current_user.username,
            "email": current_user.email,
            "user_type": current_user.user_type,
            "files": [file.model_dump(mode="json") for file in files],
            "conversations": [conv.model_dump(mode="json") for conv in conversations]
        }
    except Exception as e:
        print(f"[ERROR] Database access failed in profile route for user {current_user.id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get profile: {str(e)}")
    
    return profile_data
