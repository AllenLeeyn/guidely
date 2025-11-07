from fastapi import FastAPI, Depends
from models.db import DatabaseManager
from models.user import UserCreate

app = FastAPI(title="Guidely App")

# Global variable to hold the database manager
db_path = "guidely_api.db"
db_manager = DatabaseManager(db_path)
db_manager.initialize()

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

