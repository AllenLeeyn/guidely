from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone

from models.db import DatabaseManager
from models.user import User
from models.conversation import ConversationCreate
from models.question import QuestionCreate, QuestionWithChunks, QuestionChunk, QuestionChunkBase
from models.chunk import ChunkBase
from routes.utils import get_current_user, build_chunk_reference_snippet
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
    faiss_results = faiss.search(payload.question, k=3)

    # 3. ask llm
    if not faiss_results:
        answer = "No relevant source found."
    else:
        answer = faiss.generate_answer(
            question=payload.question,
            faiss_results=faiss_results
        )

    # 4. Sace question
    question_create = QuestionCreate(
        conversation_id=conversation.id,
        question=payload.question,
        answer=answer
    )
    question = db.questionDB.insert_question(question_create)

    # 5. Save question-chunk mappings
    chunks_to_insert = []
    question_chunks = []
    for _, chunk in faiss_results:
        snippet = build_chunk_reference_snippet(chunk, db)
        question_chunk_base = QuestionChunkBase(
            question_id=question.id,
            chunk_id=chunk.id,
            snippet=snippet
        )
        chunks_to_insert.append(question_chunk_base)
    db.questionDB.insert_question_chunks(chunks_to_insert)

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
    faiss_results = faiss.search(payload.question, k=3)

    # 4. ask llm
    if not faiss_results:
        answer = "No relevant source found."
    else:
        answer = faiss.generate_answer(
            question=payload.question,
            faiss_results=faiss_results,
            history=history
        )

    # 5. Save question
    question_create = QuestionCreate(
        conversation_id=conversation_id,
        question=payload.question,
        answer=answer
    )
    question = db.questionDB.insert_question(question_create)

    # 6. Save question-chunk mappings
    chunks_to_insert = []
    question_chunks = []
    for _, chunk in faiss_results:
        snippet = build_chunk_reference_snippet(chunk, db)
        question_chunk_base = QuestionChunkBase(
            question_id=question.id,
            chunk_id=chunk.id,
            snippet=snippet
        )
        chunks_to_insert.append(question_chunk_base)
    db.questionDB.insert_question_chunks(chunks_to_insert)

    # 7. Update conversation last_activity
    db.conversationDB.update_conversation_last_activity(
        conversation_id,
        datetime.now(timezone.utc)
    )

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

# ----------------------------
# GET /api/conversation/{conversation_id}
# ----------------------------
@router.get("/{conversation_id}", response_model=List[QuestionWithChunks])
def get_conversation_history(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: DatabaseManager = Depends(DatabaseManager.get)
):
    # 1. Get conversation
    conversation = db.conversationDB.select_conversation_by_id(conversation_id)
    if not conversation or conversation.user_id != current_user.id:
        raise HTTPException(404, "Conversation not found")

    # 2. Get all questions for the conversation
    questions = db.questionDB.select_questions_by_conversation(conversation_id)

    # 3. For each question, get associated chunks
    questions_with_chunks: List[QuestionWithChunks] = []
    for q in questions:
        q_with_chunks = db.questionDB.select_question_with_chunks(q.id)
        if q_with_chunks:
            questions_with_chunks.append(q_with_chunks)

    return questions_with_chunks