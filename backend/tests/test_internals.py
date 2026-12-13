"""Small unit tests for infrastructure helpers and edge cases."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

import app.main as main_module
from app.db_types import Money, UTCDateTime
from app.exceptions import ConflictError
from app.schemas.auth import RegisterRequest
from app.services.auth_service import AuthService
from tests.conftest import now_utc


def test_naive_event_start_is_interpreted_as_utc(client, admin_headers):
    body = {
        "code": "NAIVE-1",
        "name": "Naive time",
        "venue": "Somewhere",
        "category": "other",
        "starts_at": (now_utc() + timedelta(days=3)).replace(tzinfo=None, microsecond=0).isoformat(),
        "ticket_price": 5,
        "seats_available": 1,
    }
    response = client.post("/api/events", json=body, headers=admin_headers)
    assert response.status_code == 201
    assert response.json()["starts_at"].endswith("Z")


def test_start_time_with_offset_is_normalised_to_utc(client, admin_headers):
    start = (now_utc() + timedelta(days=3)).replace(microsecond=0)
    ist = timezone(timedelta(hours=5, minutes=30))
    body = {
        "code": "TZ-1",
        "name": "Offset time",
        "venue": "Somewhere",
        "category": "other",
        "starts_at": start.astimezone(ist).isoformat(),
        "ticket_price": 5,
        "seats_available": 1,
    }
    stored = client.post("/api/events", json=body, headers=admin_headers).json()["starts_at"]
    assert datetime.fromisoformat(stored) == start


def test_application_lifespan_initialises_the_database(monkeypatch):
    calls = []
    monkeypatch.setattr(main_module, "init_db", lambda: calls.append("init"))
    with TestClient(main_module.create_app()):
        pass
    assert calls == ["init"]


def test_application_lifespan_seeds_when_enabled(session_factory, monkeypatch):
    calls = []
    monkeypatch.setenv("SEED_ON_START", "true")
    monkeypatch.setattr(main_module, "init_db", lambda: calls.append("init"))
    monkeypatch.setattr(main_module, "SessionLocal", session_factory)
    monkeypatch.setattr(main_module, "seed_database", lambda _s, **_kw: calls.append("seed"))
    with TestClient(main_module.create_app()):
        pass
    assert calls == ["init", "seed"]


def test_column_types_pass_none_through():
    assert UTCDateTime().process_bind_param(None, None) is None
    assert UTCDateTime().process_result_value(None, None) is None
    assert Money().process_bind_param(None, None) is None
    assert Money().process_result_value(None, None) is None


def test_money_is_stored_as_exact_cents():
    money = Money()
    assert money.process_bind_param(Decimal("19.99"), None) == 1999
    assert money.process_bind_param(Decimal("0.005"), None) == 1  # half-up
    assert money.process_result_value(1999, None) == Decimal("19.99")


def test_registration_race_is_reported_as_a_conflict(session_factory, monkeypatch):
    """If the DB rejects a duplicate that slipped past the pre-check, answer 409-style."""
    with session_factory() as session:
        service = AuthService(session)

        def fail_commit():
            raise IntegrityError("INSERT", {}, Exception("UNIQUE constraint failed: users.email"))

        monkeypatch.setattr(session, "commit", fail_commit)
        try:
            service.register(RegisterRequest(email="race@example.com", full_name="Racer", password="Str0ng-pass"))
        except ConflictError as exc:
            assert "already exists" in exc.detail
        else:  # pragma: no cover
            raise AssertionError("expected ConflictError")


def test_event_code_race_is_reported_as_a_conflict(client, admin_headers, monkeypatch):
    from app.services import event_service

    monkeypatch.setattr(event_service.EventService, "_ensure_code_available", lambda *a, **k: None)
    body = {
        "code": "RACE-1",
        "name": "Race",
        "venue": "v",
        "category": "other",
        "starts_at": (now_utc() + timedelta(days=1)).isoformat(),
        "ticket_price": 1,
        "seats_available": 1,
    }
    assert client.post("/api/events", json=body, headers=admin_headers).status_code == 201
    # the pre-check is bypassed, so only the database unique constraint can stop this one
    response = client.post("/api/events", json=body, headers=admin_headers)
    assert response.status_code == 409

