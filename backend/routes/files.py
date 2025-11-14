# routes/files.py
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
from pydantic import BaseModel
from datetime import datetime
import shutil
import re

from models.db import DatabaseManager
from models.file import FileCreate
from models.user import User
from routes.utils import get_current_user, sanitize_input, require_admin, get_file_or_404
from services.annotation import annotate_file 
from services.chunking import chunk_annotated_text_file
from services.faiss import FaissManager 

router = APIRouter(prefix="/api/file", tags=["files"])

UPLOAD_DIR = Path("uploaded_files")
UPLOAD_DIR.mkdir(exist_ok=True)

SUPPORTED_FORMATS = {".txt", ".md", ".pdf", ".docx", ".html"}

ANNOTATED_DIR = Path("data")

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    db: DatabaseManager = Depends(DatabaseManager.get),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a file, save to disk, and insert metadata in DB.
    """
    require_admin(current_user)

    try:
        # 1. Check supported format
        extension = Path(file.filename).suffix.lower()
        if extension not in SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format '{extension}'. "
                       f"Allowed formats: {', '.join(SUPPORTED_FORMATS)}"
            )
        
        # 2. Sanitize filename
        original_filename = Path(file.filename).name  # prevent path traversal
        safe_filename = sanitize_input(original_filename)
        safe_filename = re.sub(r"[^\w\-.]", "_", safe_filename)
        file_path = UPLOAD_DIR / safe_filename

        # 3. Check if file already exists in DB
        existing_file = db.fileDB.select_file_by_filename(safe_filename)

        # 4. Save file (overwrite if exists)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        size = file_path.stat().st_size
        extension_clean = extension.lstrip(".")

        if existing_file:
            # File exists: increment version, update size & status
            new_version = (existing_file.version or 1) + 1
            db.fileDB.update_file_metadata(
                file_id=existing_file.id,
                version=new_version,
                size=size,
                status="pending",
                error_message=None
            )
            saved_file = db.fileDB.select_file_by_id(existing_file.id)
        else:
            # New file: insert metadata
            file_create = FileCreate(
                filename=safe_filename,
                user_id=current_user.id,
                format=extension_clean,
                size=size,
                status="pending",
                is_valid=True,
                version=1
            )
            saved_file = db.fileDB.insert_file(file_create, str(file_path))

        # 5. Annotate the file
        try:
            annotated_path = annotate_file(str(file_path))
            print(f"Annotated file saved to: {annotated_path}")
            # Optionally update DB with annotation info
            db.fileDB.update_file_metadata(
                file_id=saved_file.id,
                status="annotated"
            )
        except Exception as e:
            db.fileDB.update_file_metadata(
                file_id=saved_file.id,
                status="failed",
                error_message=str(e)
            )
            print(f"[WARNING] File annotation failed: {str(e)}")
            
        # 6. Return response
        return JSONResponse({
            "id": saved_file.id,
            "filename": saved_file.filename,
            "user_id": saved_file.user_id,
            "status": saved_file.status,
            "upload_date": saved_file.upload_date.isoformat()
        })

    except Exception as e:
        print(f"[ERROR] File upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")
    
@router.post("/index/{file_id}")
async def index_file(
    file_id: int,
    db: DatabaseManager = Depends(DatabaseManager.get),
    faiss: FaissManager = Depends(FaissManager.get),
    current_user: User = Depends(get_current_user),
    file_record: FileCreate = Depends(get_file_or_404)
):
    """
    Index a previously uploaded and annotated file.
    This includes chunking and adding embeddings to FAISS.
    """
    require_admin(current_user)

    # 1. Locate the annotated file
    annotated_path = ANNOTATED_DIR / f"{Path(file_record.filename).stem}_annotated.txt"
    if not annotated_path.exists():
        raise HTTPException(status_code=404, detail="Annotated file not found")

    source_name = Path(file_record.filename).stem

    # 3. Run chunking
    try:
        chunks = chunk_annotated_text_file(file_record.id, annotated_path)

        db.chunkDB.delete_chunks_by_file_id(file_id)
        faiss.remove_source_vectors(source_name)

        db.chunkDB.insert_chunks(chunks)
        faiss.add_chunks(source_name=source_name, chunks=chunks)

    except Exception as e:
        print(f"[ERROR] Chunking failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Chunking failed: {str(e)}")

    # 4. Update file status
    db.fileDB.update_file_metadata(
        file_id=file_id,
        status="indexed"
    )

    # 5. Return response
    return JSONResponse({
        "file_id": file_id,
        "filename": file_record.filename,
        "chunks_created": len(chunks),
        "status": "indexed"
    })

@router.get("/edit/{file_id}")
async def get_annotated_file_content(
    file_id: int,
    db: DatabaseManager = Depends(DatabaseManager.get),
    current_user: User = Depends(get_current_user),
    file_record: FileCreate = Depends(get_file_or_404)
):
    """
    Retrieve the annotated file content for editing.
    """
    require_admin(current_user)

    # Annotated file path
    annotated_path = ANNOTATED_DIR / f"{Path(file_record.filename).stem}_annotated.txt"
    if not annotated_path.exists():
        raise HTTPException(status_code=404, detail="Annotated file not found")

    try:
        with open(annotated_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        print(f"[ERROR] Reading annotated file failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to read annotated file: {str(e)}")

    return JSONResponse({
        "file_id": file_id,
        "filename": file_record.filename,
        "content": content
    })

class EditedFileContent(BaseModel):
    content: str

@router.post("/edit/{file_id}")
async def save_edited_file_content(
    file_id: int,
    data: EditedFileContent,
    db: DatabaseManager = Depends(DatabaseManager.get),
    current_user: User = Depends(get_current_user),
    file_record: FileCreate = Depends(get_file_or_404)
):
    """
    Save edited content to the annotated file and flag for re-indexing.
    """
    require_admin(current_user)
    annotated_path = ANNOTATED_DIR / f"{Path(file_record.filename).stem}_annotated.txt"
    try:
        with open(annotated_path, "w", encoding="utf-8") as f:
            f.write(data.content)
    except Exception as e:
        print(f"[ERROR] Saving edited file failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to save edited file: {str(e)}")

    # Flag file as pending for re-indexing
    new_version = (file_record.version or 1) + 1
    db.fileDB.update_file_metadata(
        file_id=file_id,
        status="pending",
        version=new_version
    )

    return JSONResponse({
        "file_id": file_id,
        "filename": file_record.filename,
        "status": "pending",
        "version": new_version,
        "message": "Edited content saved successfully"
    })
