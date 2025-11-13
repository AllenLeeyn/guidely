# routes/files.py
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
import shutil
import re
from datetime import datetime
from models.db import DatabaseManager
from models.file import FileCreate
from routes.utils import get_current_user_optional, sanitize_input
from services.annotation import annotate_file 
from services.chunking import chunk_annotated_text_file

router = APIRouter(prefix="/api/file", tags=["files"])

UPLOAD_DIR = Path("uploaded_files")
UPLOAD_DIR.mkdir(exist_ok=True)

SUPPORTED_FORMATS = {".txt", ".md", ".pdf", ".docx", ".html"}

ANNOTATED_DIR = Path("data")

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    db: DatabaseManager = Depends(DatabaseManager.get),
    current_user = Depends(get_current_user_optional)
):
    """
    Upload a file, save to disk, and insert metadata in DB.
    """
    if not current_user:
        raise HTTPException(status_code=401, detail="Login required")

    if current_user.user_type != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: Admins only")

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
    current_user = Depends(get_current_user_optional)
):
    """
    Index a previously uploaded and annotated file.
    (Step 1: Chunking only — embedding/indexing next)
    """
    if not current_user:
        raise HTTPException(status_code=401, detail="Login required")

    if current_user.user_type != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: Admins only")

    # 1. Get file metadata from DB
    file_record = db.fileDB.select_file_by_id(file_id)
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")

    # 2. Locate the annotated file
    annotated_path = ANNOTATED_DIR / f"{Path(file_record.filename).stem}_annotated.txt"
    if not annotated_path.exists():
        raise HTTPException(status_code=404, detail="Annotated file not found")

    # 3. Run chunking
    try:
        chunks = chunk_annotated_text_file(file_record.id, annotated_path)
        db.chunkDB.delete_chunks_by_file_id(file_id)  # clear old chunks if reindexing
        db.chunkDB.insert_chunks(chunks)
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