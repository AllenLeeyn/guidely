# routes/files.py
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
import shutil
from datetime import datetime
from models.db import DatabaseManager
from models.file import FileCreate
from routes.utils import get_current_user_optional

router = APIRouter(prefix="/api/file", tags=["files"])

UPLOAD_DIR = Path("uploaded_files")
UPLOAD_DIR.mkdir(exist_ok=True)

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
        # 1. Ensure user folder exists
        file_path = UPLOAD_DIR / file.filename

        # 2. Save the uploaded file to disk
        if file_path.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
            file_path = UPLOAD_DIR / new_name

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # 3. Collect file info
        size = file_path.stat().st_size
        extension = Path(file.filename).suffix.lower().lstrip(".") if "." in file.filename else None

        # 4. Insert metadata into the DB
        file_create = FileCreate(
            filename=file.filename,
            user_id=current_user.id,
            format=extension,
            size=size,
            status="pending",
            is_valid=True,
        )
        saved_file = db.fileDB.insert_file(file_create, str(file_path))

        # 5. Return response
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
