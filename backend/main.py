from fastapi import FastAPI, Depends
from pathlib import Path
from models.db import DatabaseManager
from models.user import UserCreate

app = FastAPI(title="Guidely App")

# Paths
db_path = "guidely_api.db"
schema_path = Path(__file__).parent / "models/guidely_api.sql"

# Initialize DatabaseManager
db_manager = DatabaseManager(db_path=db_path, schema_path=schema_path)

# Add default admin user
default_admin = UserCreate(
    username="admin",
    email="admin@example.com",
    password="admin123",
    user_type="admin"
)

# Check if admin exists
existing_admin = db_manager.userDB.select_user_by_id(1)
if not existing_admin:
    db_manager.userDB.insert_user(default_admin)
    print("Default admin user created.")

@app.get("/")
async def root():
    return {"message": "Guidely API is running!"}

