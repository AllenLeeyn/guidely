from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from models.db import DatabaseManager
from models.file import File
from models.conversation import ConversationDB, Conversation
from routes.utils import get_current_user_optional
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
    current_user = Depends(get_current_user_optional),
    db: DatabaseManager = Depends(DatabaseManager.get)
):
    if not current_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    profile_data = {
        "username": current_user.username,
        "email": current_user.email,
        "user_type": current_user.user_type,
        "files": [],
        "conversations": []
    }

    if current_user.user_type == "admin":
        # Admin sees all files
        files: List[File] = db.fileDB.select_files()  # no filters -> all files
        profile_data["files"] = [file.model_dump(mode="json") for file in files]
    else:
        # Regular user sees their conversations
        conversations: List[Conversation] = db.conversationDB.select_conversations_by_user(current_user.id)
        profile_data["conversations"] = [conv.model_dump(mode="json") for conv in conversations]

    return profile_data
