"""Settings and database engine configuration."""
from app.config import normalise_database_url
from app.database import make_engine


def test_render_style_postgres_urls_use_the_psycopg_driver():
    assert normalise_database_url("postgres://u:p@host/db") == "postgresql+psycopg://u:p@host/db"
    assert normalise_database_url("postgresql://u:p@host/db") == "postgresql+psycopg://u:p@host/db"


def test_other_urls_are_left_alone():
    assert normalise_database_url("sqlite:///./x.db") == "sqlite:///./x.db"
    assert normalise_database_url("postgresql+psycopg://u:p@h/db") == "postgresql+psycopg://u:p@h/db"


def test_postgres_engine_enables_pool_pre_ping():
    engine = make_engine("postgresql+psycopg://u:p@localhost/db")
    assert engine.pool._pre_ping is True
    engine.dispose()


def test_get_settings_accepts_postgres_url_fallback(monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_URL", "postgres://u:p@host/db")
    try:
        assert get_settings().database_url == "postgresql+psycopg://u:p@host/db"
    finally:
        get_settings.cache_clear()
