"""SQLAlchemy engine, session factory and declarative base."""
import os
from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Declarative base class for all ORM models."""


def make_engine(url: str) -> Engine:
    """Create an engine with SQLite concurrency guards or serverless Postgres pooling."""
    options: dict = {}
    if url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False, "timeout": 15}
    else:
        options["pool_pre_ping"] = True
        options["pool_size"] = int(os.getenv("DB_POOL_SIZE", "2"))
        options["max_overflow"] = int(os.getenv("DB_MAX_OVERFLOW", "3"))
        options["pool_recycle"] = 300
        options["pool_timeout"] = 10
    engine = create_engine(url, **options)

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record) -> None:  # pragma: no cover - trivial
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db() -> None:
    """Create tables that do not exist yet and apply safe additive column upgrades."""
    import app.models  # noqa: F401  - registers the models on Base.metadata

    Base.metadata.create_all(engine)
    cols = {col["name"] for col in inspect(engine).get_columns("users")}
    if "token_version" not in cols:  # pragma: no cover - existing DB upgrade
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 1"))


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding one session per request."""
    with SessionLocal() as session:
        yield session
