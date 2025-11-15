from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import os

from models.db import DatabaseManager
from services.faiss import FaissManager

from routes import auth
from routes import profile
from routes import files
from routes import ask

GENAI_API_KEY = os.getenv("GENAI_API_KEY")
if not GENAI_API_KEY:
    raise RuntimeError("Environment variable GENAI_API_KEY not set")

app = FastAPI(title="Guidely App")

# Paths
db_path = "guidely_api.db"
schema_path = Path(__file__).parent / "models/guidely_api.sql"
frontend_path = Path(__file__).parent.parent / "frontend" / "dist"

# Initialize DatabaseManager
db_manager = DatabaseManager(db_path=db_path, schema_path=schema_path)

# Initialize FaissManager
faiss_manager = FaissManager(
    db=db_manager,
    embedding_dim=1536,
    api_key=GENAI_API_KEY,
)

# Routers
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(files.router)
app.include_router(ask.router)

# Serve frontend static files
app.mount("/assets", StaticFiles(directory=frontend_path / "assets"), name="assets")

# Catch-all for SPA
@app.get("/{full_path:path}")
async def catch_all(full_path: str):
    return FileResponse(frontend_path / "index.html")

