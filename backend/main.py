from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from dotenv import load_dotenv
import os

from models.db import DatabaseManager
from models.user import UserCreate
from services.faiss import FaissManager

from routes import auth
from routes import profile
from routes import files
from routes import ask

load_dotenv()
app = FastAPI(title="Guidely App")

# Paths
db_path = "guidely_api.db"
schema_path = Path(__file__).parent / "models/guidely_api.sql"
frontend_path = Path(__file__).parent.parent / "frontend" / "dist"

# Initialize DatabaseManager
db_manager = DatabaseManager(db_path=db_path, schema_path=schema_path)

admin_username = os.getenv("ADMIN_USERNAME", "admin")
admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com")
admin_password = os.getenv("ADMIN_PASSWORD", "passW0RD!")

existing_admin = db_manager.userDB.select_user_by_username_or_email(admin_username, admin_email)

if not existing_admin:
    admin_user = UserCreate(
        username=admin_username,
        email=admin_email,
        password=admin_password,
        user_type="admin",
        is_active=True
    )
    db_manager.userDB.insert_user(admin_user)
    print(f"Admin user created: {admin_username} / {admin_email}")
else:
    print(f"Admin user already exists: {existing_admin.username}")

# Initialize FaissManager
faiss_manager = FaissManager(
    db=db_manager,
    embedding_dim=1536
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

