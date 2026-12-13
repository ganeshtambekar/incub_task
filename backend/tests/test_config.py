"""Settings parsing."""
from app.config import normalise_database_url


def test_render_style_postgres_urls_use_the_psycopg_driver():
    assert normalise_database_url("postgres://u:p@host/db") == "postgresql+psycopg://u:p@host/db"
    assert normalise_database_url("postgresql://u:p@host/db") == "postgresql+psycopg://u:p@host/db"


def test_other_urls_are_left_alone():
    assert normalise_database_url("sqlite:///./x.db") == "sqlite:///./x.db"
    assert normalise_database_url("postgresql+psycopg://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
