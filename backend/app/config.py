"""Application settings, loaded once from environment variables."""
import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    """Immutable runtime configuration."""

    database_url: str
    secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    bcrypt_rounds: int
    cors_origins: tuple[str, ...]


def normalise_database_url(url: str) -> str:
    """Map host-provided ``postgres://`` URLs onto SQLAlchemy's psycopg 3 driver."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


@lru_cache
def get_settings() -> Settings:
    """Read settings from the environment (cached for the process lifetime)."""
    origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    raw_db_url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or "sqlite:///./ticket_booking.db"
    return Settings(
        database_url=normalise_database_url(raw_db_url),
        secret_key=os.getenv("SECRET_KEY", "dev-only-secret-change-me-in-production-0123456789"),
        jwt_algorithm="HS256",
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")),
        bcrypt_rounds=int(os.getenv("BCRYPT_ROUNDS", "12")),
        cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
    )
