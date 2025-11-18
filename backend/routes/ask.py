from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
from time import perf_counter
import hashlib

from models.db import DatabaseManager
from models.user import User
from models.conversation import ConversationCreate
from models.question import QuestionCreate, QuestionWithChunks, QuestionChunkBase
from models.chunk import ChunkBase
from routes.utils import get_current_user, build_chunk_reference_snippet
from services.faiss import FaissManager
from services.exceptions import EmbeddingError, IndexOperationError, LlmGenerationError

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
    start_time = perf_counter()

    if not payload.question.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Question cannot be empty"
        )

    try:
        preview = ask_question_preview(
            question_text=payload.question,
            db=db,
            faiss=faiss
        )

        raw_title = payload.question.strip()
        short_title = raw_title[:120] + ("…" if len(raw_title) > 120 else "")
        conv_create = ConversationCreate(user_id=current_user.id, title=short_title)
        
        conversation = db.conversationDB.insert_conversation(conv_create)

        elapsed = perf_counter() - start_time
        preview["answer_text"] += f"\n\n[Processed in {elapsed:.3f} seconds]"

        qwc = save_question(
            question_text=payload.question,
            conversation_id=conversation.id,
            db=db,
            preview_data=preview
        )

        return qwc

    except (EmbeddingError, IndexOperationError) as e:
        # Catch retrieval failures (embedding API down, FAISS I/O errors, DB issues)
        print(f"RAG Retrieval/Storage Component Failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"The retrieval system is currently unavailable. Please try again. Details: {e}"
        )
    except LlmGenerationError as e:
        # Catch LLM generation failures (e.g., Gemini API quota, network failure)
        print(f"RAG Generation Component Failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to generate a response. The language model service is unavailable. Details: {e}"
        )
    except HTTPException as e:
        # Re-raise explicit HTTP errors (e.g., 404 from ask_question_preview)
        raise e
    except Exception as e:
        print(f"FATAL: Unexpected error in ask_new: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected server error occurred while starting a new conversation."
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
    start_time = perf_counter()

    if not payload.question.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Question cannot be empty"
        )

    try:
        conversation = db.conversationDB.select_conversation_by_id(conversation_id)
        if not conversation or conversation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Conversation not found or access denied."
            )
        
        history = db.questionDB.select_questions_by_conversation(conversation_id)

        preview = ask_question_preview(
            question_text=payload.question,
            db=db,
            faiss=faiss,
            history=history
        )
        
        elapsed = perf_counter() - start_time
        preview["answer_text"] += f"\n\n[Processed in {elapsed:.3f} seconds]"

        qwc = save_question(
            question_text=payload.question,
            conversation_id=conversation_id,
            db=db,
            preview_data=preview
        )

        db.conversationDB.update_conversation_last_activity(
            conversation_id,
            datetime.now(timezone.utc)
        )

        return qwc

    except (EmbeddingError, IndexOperationError) as e:
        # Catch retrieval failures (embedding API down, FAISS I/O errors, DB issues)
        print(f"RAG Retrieval/Storage Component Failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"The retrieval system is currently unavailable. Please try again. Details: {e}"
        )
    except LlmGenerationError as e:
        # Catch LLM generation failures (e.g., Gemini API quota, network failure)
        print(f"RAG Generation Component Failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to generate a response. The language model service is unavailable. Details: {e}"
        )
    except HTTPException as e:
        # Re-raise explicit HTTP errors (e.g., 404 from ask_question_preview)
        raise e
    except Exception as e:
        print(f"FATAL: Unexpected error in ask_continue: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected server error occurred while continuing the conversation."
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
    try:
        conversation = db.conversationDB.select_conversation_by_id(conversation_id)
        if not conversation or conversation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Conversation not found or access denied."
            )

        questions = db.questionDB.select_questions_by_conversation(conversation_id)

        questions_with_chunks: List[QuestionWithChunks] = []
        for q in questions:
            q_with_chunks = db.questionDB.select_question_with_chunks(q.id)
            if q_with_chunks:
                questions_with_chunks.append(q_with_chunks)

        return questions_with_chunks
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"FATAL: Database error while fetching conversation history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation history due to a server error."
        )

def get_question_hash(question_text: str) -> str:
    normalized = question_text.strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def ask_question_preview(
    question_text: str,
    db: DatabaseManager,
    faiss: FaissManager,
    history: Optional[list] = None
) -> dict:
    """
    Generate answer and search results without saving anything to DB.
    Returns:
        - answer_text: str
        - faiss_results: list of (distance, chunk)
    """
    faiss_results = faiss.search(question_text, k=3)

    # Determine answer
    if not faiss_results:
        answer_text = "No relevant source found."
        raise HTTPException(status_code=404, detail=answer_text)
    else:
        try:
            answer_text = faiss.generate_answer(
                question=question_text,
                faiss_results=faiss_results,
                history=history
            )
        except LlmGenerationError:
            raise
        except Exception as e:
            # Catch unexpected errors during the generation phase
            raise LlmGenerationError(f"Unexpected error during RAG generation: {e}")

    return {
        "answer_text": answer_text,
        "faiss_results": faiss_results,
    }

def save_question(
    question_text: str,
    conversation_id: int,
    db: DatabaseManager,
    preview_data: dict
) -> QuestionWithChunks:
    """
    Save the question and associated chunks to the DB using preview data.
    """
    # 1. Save question
    question_create = QuestionCreate(
        conversation_id=conversation_id,
        question=question_text,
        answer=preview_data["answer_text"]
    )
    question = db.questionDB.insert_question(question_create)

    # 2. Save question-chunk mappings
    question_chunks = []
    for i, (distance, chunk) in enumerate(preview_data["faiss_results"]):
        snippet = build_chunk_reference_snippet(chunk, db, distance)
        
        citation_num = i + 1
        final_snippet = f"[^{citation_num}]: {snippet}"
        
        question_chunks.append(
            QuestionChunkBase(
                question_id=question.id,
                chunk_id=chunk.id,
                snippet=final_snippet
            )
        )
    question_chunks_db = db.questionDB.insert_question_chunks(question_chunks)

    return QuestionWithChunks(
        id=question.id,
        conversation_id=question.conversation_id,
        question=question.question,
        answer=question.answer,
        content_hash=question.content_hash,
        vector_id=question.vector_id,
        created_at=question.created_at,
        chunks=question_chunks_db
    )
