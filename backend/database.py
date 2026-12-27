import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Load environment variables from .env
load_dotenv()

# Locate the main project folder
project_root = Path(__file__).resolve().parent.parent

# Local SQLite database location
db_path = project_root / "twiggy_genie.db"

# Read the Neon connection URL, if configured
database_url = os.getenv("DATABASE_URL", "").strip()

if database_url:
    # Use the psycopg 3 SQLAlchemy driver for PostgreSQL
    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    # Neon PostgreSQL connection
    engine = create_engine(
        database_url,
        pool_pre_ping=True
    )

else:
    # Local SQLite fallback
    sqlite_url = URL.create(
        drivername="sqlite",
        database=str(db_path)
    )

    engine = create_engine(
        sqlite_url,
        connect_args={"check_same_thread": False}
    )

# Create database sessions
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# Base class for all database models
class Base(DeclarativeBase):
    pass


# Provide database sessions
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# Test database connection
if __name__ == "__main__":
    with engine.connect():
        print("DATABASE CONNECTION SUCCESSFUL")
        print("Database type:", engine.dialect.name)

        if engine.dialect.name == "sqlite":
            print("Database location:", db_path)