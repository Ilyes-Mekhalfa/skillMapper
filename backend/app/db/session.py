"""Lazy synchronous PostgreSQL engine and session dependencies."""

import logging
from collections.abc import Generator
from threading import Lock
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

SessionLocal = sessionmaker[Session](
    autoflush=False,
    expire_on_commit=False,
    class_=Session,
)

_engine: Engine | None = None
_engine_url: str | None = None
_engine_lock = Lock()


def get_engine(settings: Settings | None = None) -> Engine:
    """Create the synchronous database engine only when it is first needed."""
    global _engine, _engine_url

    database_settings = settings or get_settings()
    database_url = database_settings.DATABASE_URL
    with _engine_lock:
        if _engine is None or _engine_url != database_url:
            if _engine is not None:
                _engine.dispose()
            _engine = create_engine(
                database_url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=5,
                pool_recycle=300,
                connect_args={"connect_timeout": 10, "prepare_threshold": None},
            )
            _engine_url = database_url
        return _engine


def dispose_engine() -> None:
    """Dispose the engine if it has been created."""
    global _engine, _engine_url

    with _engine_lock:
        if _engine is not None:
            _engine.dispose()
            _engine = None
            _engine_url = None


def get_db(
    settings: Annotated[Settings, Depends(get_settings)],
) -> Generator[Session, None, None]:
    """Yield a synchronous SQLAlchemy session and always close it."""
    session = SessionLocal(bind=get_engine(settings))
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_database(settings: Settings | None = None) -> bool:
    """Run a lightweight connectivity check without logging connection details."""
    try:
        with get_engine(settings).connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        logger.warning("Database health check failed.")
        return False
