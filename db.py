from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import sqlite3

# Database URL (adjust the path to your SQLite database)
SQLALCHEMY_DATABASE_URL = "sqlite:///D:/workspace/mvp_interview_ai/ai-interview-assistant/server/ai_interview.db"

# Create the SQLAlchemy engine
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}  # Required for SQLite
)

# Create a configured "Session" class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create a base class for the ORM models
Base = declarative_base()

# Dependency to get a database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Function to execute raw SQL commands
def execute_sql(sql_command: str):
    """
    Execute a raw SQL command on the database.
    
    Args:
        sql_command (str): The SQL command to execute.
    """
    try:
        # Connect to the database using sqlite3
        conn = sqlite3.connect("D:/workspace/mvp_interview_ai/ai-interview-assistant/server/ai_interview.db")
        cursor = conn.cursor()
        cursor.executescript(sql_command)
        conn.commit()
        print("SQL command executed successfully.")
    except Exception as e:
        print(f"Error executing SQL command: {e}")
    finally:
        conn.close()

# Example usage: Run this script directly to execute SQL commands
if __name__ == "__main__":
    # Example SQL commands to add the position column and set initial positions
    sql_commands = """
    ALTER TABLE interview_sessions ADD COLUMN position INTEGER NOT NULL DEFAULT 0;
    UPDATE interview_sessions SET position = (SELECT COUNT(*) FROM interview_sessions AS t2 WHERE t2.created_at <= interview_sessions.created_at);
    """
    execute_sql(sql_commands)