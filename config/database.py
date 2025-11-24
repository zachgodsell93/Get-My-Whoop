"""
Database configuration and session management.
Supports both SQLite and PostgreSQL with easy switching via DATABASE_URL.
"""

import os
from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class DatabaseManager:
    """Manages database connections and sessions."""

    def __init__(self, database_url: str | None = None):
        """
        Initialize database manager.

        Args:
            database_url: Database connection URL. If None, reads from DATABASE_URL env var.
                         Examples:
                         - SQLite: sqlite:///whoop_data.db
                         - PostgreSQL: postgresql://user:pass@localhost:5432/whoop_db
        """
        self.database_url = database_url or os.getenv(
            "DATABASE_URL", "sqlite:///whoop_data.db"
        )

        # Create engine with appropriate settings
        self.engine = self._create_engine()

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

    def _create_engine(self) -> Engine:
        """Create SQLAlchemy engine with appropriate configuration."""
        # Different settings for SQLite vs PostgreSQL
        if self.database_url.startswith("sqlite"):
            # SQLite specific settings
            engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False},
                echo=False  # Set to True for SQL logging
            )

            # Enable foreign keys for SQLite
            @event.listens_for(engine, "connect")
            def set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

            return engine
        else:
            # PostgreSQL and other databases
            return create_engine(
                self.database_url,
                pool_size=5,
                max_overflow=10,
                echo=False  # Set to True for SQL logging
            )

    def create_all_tables(self):
        """Create all tables in the database."""
        from models.schema import Base
        Base.metadata.create_all(bind=self.engine)

    def drop_all_tables(self):
        """Drop all tables in the database. Use with caution!"""
        from models.schema import Base
        Base.metadata.drop_all(bind=self.engine)

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Get a database session as a context manager.

        Usage:
            with db_manager.get_session() as session:
                # Use session here
                session.add(user)
                session.commit()
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


# Global database manager instance
_db_manager: DatabaseManager | None = None


def get_db_manager() -> DatabaseManager:
    """Get the global database manager instance."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


def get_db_session() -> Generator[Session, None, None]:
    """
    Get a database session. Convenience function.

    Usage:
        with get_db_session() as session:
            users = session.query(User).all()
    """
    db_manager = get_db_manager()
    with db_manager.get_session() as session:
        yield session
