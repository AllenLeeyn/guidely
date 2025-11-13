import sqlite3
from pathlib import Path

# Import your DB modules
from models.user import UserDB
from models.session import SessionDB
from models.conversation import ConversationDB
from models.question import QuestionDB
from models.file import FileDB
from models.chunk import ChunkDB


class DatabaseManager:
    _instance = None

    db_path: str
    schema_path: str
    connection: sqlite3.Connection
    userDB: UserDB
    sessionDB: SessionDB
    conversationDB: ConversationDB
    questionDB: QuestionDB
    fileDB: FileDB
    chunkDB: ChunkDB

    def __init__(self, db_path: str, schema_path: str):
        self.db_path = db_path
        self.schema_path = Path(schema_path)
        self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row

        # Initialize DB modules
        self.userDB = UserDB(self.connection)
        self.sessionDB = SessionDB(self.connection)
        self.conversationDB = ConversationDB(self.connection)
        self.questionDB = QuestionDB(self.connection)
        self.fileDB = FileDB(self.connection)
        self.chunkDB = ChunkDB(self.connection)

        # Ensure DB schema exists
        if not self._has_schema():
            print("Schema not found — initializing database...")
            self.initialize()

    def _has_schema(self) -> bool:
        """Return True if required tables exist."""
        try:
            cur = self.connection.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users';")
            return cur.fetchone() is not None
        except sqlite3.Error:
            return False

    def initialize(self):
        if not self.schema_path.exists():
            raise FileNotFoundError(f"Schema file {self.schema_path} not found.")
        with open(self.schema_path, "r", encoding="utf-8") as f:
            schema_sql = f.read()
        with self.connection as conn:
            conn.executescript(schema_sql)
        print("Database initialized successfully.")

    def close(self):
        if self.connection:
            self.connection.close()
            self.connection = None

    @classmethod
    def get(cls):
        """
        FastAPI dependency method to return the shared DatabaseManager instance.
        Usage: db: DatabaseManager = Depends(DatabaseManager.get)
        """
        if cls._instance is None:
            db_path = "guidely_api.db"
            schema_path = Path(__file__).parent / "guidely_api.sql"
            cls._instance = cls(db_path=db_path, schema_path=schema_path)
        return cls._instance
