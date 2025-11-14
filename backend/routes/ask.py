from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from models.db import DatabaseManager
from models.user import User
from models.conversation import ConversationCreate
from models.question import QuestionCreate, QuestionWithChunks, QuestionChunk
from models.chunk import ChunkBase
from routes.utils import get_current_user
from services.faiss import FaissManager

router = APIRouter(prefix="/api/ask", tags=["ask"])

# ----------------------------
# Request Schemas
# ----------------------------
class AskRequest(BaseModel):
    question: str


# ----------------------------
# POST /api/ask/new
# ----------------------------
@router.post("/new", response_model=QuestionWithChunks)
def ask_new(
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: DatabaseManager = Depends(DatabaseManager.get),
    faiss: FaissManager = Depends(FaissManager.get)
):
    if not payload.question.strip():
        raise HTTPException(400, "Question cannot be empty")

    # 1. Create a new conversation
    conv_create = ConversationCreate(user_id=current_user.id)
    conversation = db.conversationDB.insert_conversation(conv_create)

    # 2. Search for relevant chunks
    faiss_results = faiss.search(payload.question, k=5)

    # 3. ask llm
    answer = "LLM answer based on question and chunks"

    # 4. Sace question
    question_create = QuestionCreate(
        conversation_id=conversation.id,
        question=payload.question,
        answer=answer
    )
    question = db.questionDB.insert_question(question_create)

    # 5. Save question-chunk mappings
    question_chunks: List[QuestionChunk] = []
    for _, chunk in faiss_results:
        db.questionDB.insert_question_chunks([{
            "question_id": question.id,
            "chunk_id": chunk.id,
            "snippet": chunk.text
        }])
        question_chunks.append(
            QuestionChunk(
                id=chunk.id,  # optionally assign DB id if available
                question_id=question.id,
                chunk_id=chunk.id,
                snippet=chunk.text,
                chunk=ChunkBase(
                    file_id=chunk.file_id,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    size=chunk.size,
                    page=chunk.page,
                    header=chunk.header
                )
            )
        )

    # 6. Return QuestionWithChunks
    return QuestionWithChunks(
        id=question.id,
        conversation_id=question.conversation_id,
        question=question.question,
        answer=question.answer,
        content_hash=question.content_hash,
        vector_id=question.vector_id,
        created_at=question.created_at,
        chunks=question_chunks
    )


# --------------------------
# POST /ask/{conversation_id}
# --------------------------
@router.post("/{conversation_id}", response_model=QuestionWithChunks)
def ask_continue(
    conversation_id: int,
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: DatabaseManager = Depends(DatabaseManager.get),
    faiss: FaissManager = Depends(FaissManager.get)
):
    # 1. Get conversation
    conversation = db.conversationDB.select_conversation_by_id(conversation_id)
    if not conversation or conversation.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # 2. Retrieve conversation history for LLM context (optional)
    history = db.questionDB.select_questions_by_conversation(conversation_id)

    # 3. Search for relevant chunks
    faiss_results = faiss.search(payload.question, k=5)

    # 4. Generate answer (placeholder for LLM)
    answer = "LLM answer based on question, chunks, and conversation history"

    # 5. Save question
    question_create = QuestionCreate(
        conversation_id=conversation_id,
        question=payload.question,
        answer=answer
    )
    question = db.questionDB.insert_question(question_create)

    # 6. Save question-chunk mappings
    question_chunks: List[QuestionChunk] = []
    for _, chunk in faiss_results:
        db.questionDB.insert_question_chunks([{
            "question_id": question.id,
            "chunk_id": chunk.id,
            "snippet": chunk.text
        }])
        question_chunks.append(
            QuestionChunk(
                id=chunk.id,
                question_id=question.id,
                chunk_id=chunk.id,
                snippet=chunk.text,
                chunk=ChunkBase(
                    file_id=chunk.file_id,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    size=chunk.size,
                    page=chunk.page,
                    header=chunk.header
                )
            )
        )

    # 7. Update conversation last_activity
    db.conversationDB.update_conversation_last_activity(conversation_id, datetime.utcnow())

    # 8. Return QuestionWithChunks
    return QuestionWithChunks(
        id=question.id,
        conversation_id=question.conversation_id,
        question=question.question,
        answer=question.answer,
        content_hash=question.content_hash,
        vector_id=question.vector_id,
        created_at=question.created_at,
        chunks=question_chunks
    )