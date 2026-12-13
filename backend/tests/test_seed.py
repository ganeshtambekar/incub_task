"""Tests for the demo-data seeding helper."""
from sqlalchemy import func, select

from app.models import Event, Role, User
from app.seed import seed_database
from tests.conftest import now_utc


def test_seed_creates_an_admin_who_can_log_in(client, session_factory):
    with session_factory() as session:
        seed_database(session, admin_email="boss@example.com", admin_password="Admin@12345")
    response = client.post("/api/auth/login", json={"email": "boss@example.com", "password": "Admin@12345"})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == Role.ADMIN


def test_seed_is_idempotent(session_factory):
    with session_factory() as session:
        seed_database(session, admin_email="boss@example.com", admin_password="Admin@12345")
        seed_database(session, admin_email="boss@example.com", admin_password="Admin@12345")
        assert session.scalar(select(func.count()).select_from(User)) == 1
        events = session.scalar(select(func.count()).select_from(Event))
    with session_factory() as session:
        seed_database(session, admin_email="boss@example.com", admin_password="Admin@12345")
        assert session.scalar(select(func.count()).select_from(Event)) == events


def test_seed_creates_upcoming_sample_events_with_unique_codes(session_factory):
    with session_factory() as session:
        seed_database(session, admin_email="boss@example.com", admin_password="Admin@12345")
        events = list(session.scalars(select(Event)))
    assert len(events) >= 8
    assert len({e.code for e in events}) == len(events)
    assert all(e.starts_at > now_utc() for e in events)
    assert {"concert", "conference", "sports", "theatre"} <= {e.category for e in events}


def test_seed_can_skip_sample_events(session_factory):
    with session_factory() as session:
        seed_database(session, admin_email="boss@example.com", admin_password="Admin@12345", sample_events=False)
        assert session.scalar(select(func.count()).select_from(Event)) == 0
