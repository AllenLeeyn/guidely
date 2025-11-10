from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pathlib import Path
from models.db import DatabaseManager
from routes import auth
from routes import profile

app = FastAPI(title="Guidely App")

# Paths
db_path = "guidely_api.db"
schema_path = Path(__file__).parent / "models/guidely_api.sql"
frontend_path = Path(__file__).parent.parent / "frontend" / "dist"

# Initialize DatabaseManager
db_manager = DatabaseManager(db_path=db_path, schema_path=schema_path)

# Routers
app.include_router(auth.router)
app.include_router(profile.router)

# Serve frontend static files
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
