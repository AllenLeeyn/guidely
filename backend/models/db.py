import sqlite3
from pathlib import Path

# Import your DB modules
from models.user import UserDB
from models.session import SessionDB
from models.conversation import ConversationDB
from models.question import QuestionDB
from models.file import FileDB


class DatabaseManager:
    userDB: UserDB
    sessionDB: SessionDB
    conversationDB: ConversationDB
    questionDB: QuestionDB
    fileDB: FileDB

    def __init__(self, db_path: str, initialize: bool = False):
        """
        Initialize DatabaseManager.

        :param db_path: Path to SQLite database file.
        :param initialize: If True, will initialize DB schema from guidely_api.sql
        """
        self.db_path = db_path
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row

        # Initialize DB modules
        self.userDB = UserDB(self.connection)
        self.sessionDB = SessionDB(self.connection)
        self.conversationDB = ConversationDB(self.connection)
        self.questionDB = QuestionDB(self.connection)
        self.fileDB = FileDB(self.connection)

        if initialize:
            self._initialize_db()

    def _initialize_db(self):
        """Initialize the database by reading schema from SQL file."""
        schema_file = Path(__file__).parent / "guidely_api.sql"
        if not schema_file.exists():
            raise FileNotFoundError(f"Schema file {schema_file} does not exist.")

        with open(schema_file, "r", encoding="utf-8") as f:
            schema_sql = f.read()

        try:
            cursor = self.connection.cursor()
            cursor.executescript(schema_sql)
            self.connection.commit()
            print("Database initialized successfully.")
        except sqlite3.Error as e:
            print(f"Error initializing database: {e}")


    def initialize(self):
        """Public method to initialize the DB schema."""
        self._initialize_db()

    def close(self):
        """Close the database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None

