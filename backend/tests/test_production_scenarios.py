"""Production-readiness tests for concurrency spikes, stolen JWT defense, and rate limiting."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from app.database import make_engine
from app.exceptions import BusinessRuleError, ConflictError
from app.models import Booking, Event
from app.schemas.auth import RegisterRequest
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from tests.conftest import now_utc


# ------------------------------------------------------- Scenario 1: High concurrency & scale
def test_postgres_engine_uses_serverless_pool_limits(monkeypatch):
    monkeypatch.setenv("DB_POOL_SIZE", "2")
    monkeypatch.setenv("DB_MAX_OVERFLOW", "3")
    engine = make_engine("postgresql+psycopg://u:p@localhost/db")
    try:
        assert engine.pool._pre_ping is True
        assert engine.pool.size() == 2
        assert engine.pool._max_overflow == 3
    finally:
        engine.dispose()


def test_events_and_bookings_support_bounded_pagination(client, admin_headers, user_headers, make_event):
    e1 = make_event(code="PAGE-1", starts_at=now_utc() + timedelta(days=1))
    e2 = make_event(code="PAGE-2", starts_at=now_utc() + timedelta(days=2))
    e3 = make_event(code="PAGE-3", starts_at=now_utc() + timedelta(days=3))

    page = client.get("/api/events?limit=2&offset=1", headers=user_headers)
    assert page.status_code == 200
    assert [e["code"] for e in page.json()] == ["PAGE-2", "PAGE-3"]

    search_page = client.get("/api/events/search?q=PAGE-&limit=1&offset=1", headers=user_headers)
    assert search_page.status_code == 200
    assert [e["code"] for e in search_page.json()] == ["PAGE-2"]

    for eid in (e1.id, e2.id, e3.id):
        assert client.post(f"/api/events/{eid}/book", json={"tickets": 1}, headers=user_headers).status_code == 201

    bookings_page = client.get("/api/bookings/me?limit=2&offset=1", headers=user_headers)
    assert bookings_page.status_code == 200
    assert len(bookings_page.json()) == 2

    assert client.get("/api/events?limit=501", headers=admin_headers).status_code == 422


def test_concurrent_user_surge_never_oversells_or_duplicates_accounts(session_factory, make_user, make_event):
    event = make_event(code="SURGE-1", seats_available=5)
    users = [make_user(email=f"buyer{i}@example.com") for i in range(15)]

    def attempt_book(user_id: int) -> str:
        with session_factory() as session:
            from app.models import User

            buyer = session.get(User, user_id)
            try:
                BookingService(session).book(buyer, event.id, tickets=1)
                return "booked"
            except BusinessRuleError:
                return "rejected"

    with ThreadPoolExecutor(max_workers=15) as pool:
        results = list(pool.map(attempt_book, [u.id for u in users]))

    assert results.count("booked") == 5
    assert results.count("rejected") == 10

    with session_factory() as session:
        refreshed = session.get(Event, event.id)
        assert refreshed.seats_available == 0
        confirmed = session.query(Booking).filter(Booking.event_id == event.id).count()
        assert confirmed == 5

    # Also verify concurrent registration race for the same email yields 1 success + 9 conflicts.
    def attempt_register(idx: int) -> str:
        with session_factory() as session:
            try:
                AuthService(session).register(
                    RegisterRequest(email="surge@example.com", full_name=f"User {idx}", password="Password123!")
                )
                return "created"
            except ConflictError:
                return "conflict"

    with ThreadPoolExecutor(max_workers=10) as pool:
        reg_results = list(pool.map(attempt_register, range(10)))

    assert reg_results.count("created") == 1
    assert reg_results.count("conflict") == 9


# ------------------------------------------------------- Scenario 2: Stolen JWT & admin defense
def test_logout_revokes_stolen_jwt_immediately(client, admin):
    token = client.post("/api/auth/login", json={"email": admin.email, "password": "Password123!"}).json()[
        "access_token"
    ]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    # Replaying the exact same JWT after logout must fail with 401.
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert client.post(
        "/api/events",
        json={
            "code": "HACK-1",
            "name": "Hack",
            "venue": "V",
            "category": "other",
            "starts_at": (now_utc() + timedelta(days=2)).isoformat(),
            "ticket_price": 10,
            "seats_available": 10,
        },
        headers=headers,
    ).status_code == 401


def test_logout_all_invalidates_every_active_admin_jwt(client, admin):
    token_legit = client.post("/api/auth/login", json={"email": admin.email, "password": "Password123!"}).json()[
        "access_token"
    ]
    token_hacker = client.post("/api/auth/login", json={"email": admin.email, "password": "Password123!"}).json()[
        "access_token"
    ]
    assert client.post("/api/auth/logout-all", headers={"Authorization": f"Bearer {token_legit}"}).status_code == 204

    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token_legit}"}).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token_hacker}"}).status_code == 401

    fresh = client.post("/api/auth/login", json={"email": admin.email, "password": "Password123!"}).json()[
        "access_token"
    ]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {fresh}"}).status_code == 200


def test_admin_token_has_shorter_ttl_than_regular_user_token(client, user, admin):
    import jwt

    from app.config import get_settings

    settings = get_settings()
    admin_token = client.post("/api/auth/login", json={"email": admin.email, "password": "Password123!"}).json()[
        "access_token"
    ]
    user_token = client.post("/api/auth/login", json={"email": user.email, "password": "Password123!"}).json()[
        "access_token"
    ]
    admin_claims = jwt.decode(admin_token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    user_claims = jwt.decode(user_token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    assert admin_claims["exp"] - admin_claims["iat"] == settings.admin_token_expire_minutes * 60
    assert user_claims["exp"] - user_claims["iat"] == settings.access_token_expire_minutes * 60


def test_admin_ip_allowlist_blocks_stolen_jwt_from_unknown_ip(client, admin_headers, monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("ADMIN_IP_ALLOWLIST", "10.0.0.0/8, 203.0.113.5")
    payload = {
        "code": "IP-1",
        "name": "Allowed",
        "venue": "V",
        "category": "other",
        "starts_at": (now_utc() + timedelta(days=2)).isoformat(),
        "ticket_price": 10,
        "seats_available": 10,
    }
    try:
        blocked = client.post(
            "/api/events", json=payload, headers={**admin_headers, "X-Forwarded-For": "198.51.100.77"}
        )
        assert blocked.status_code == 403

        allowed_ip = client.post(
            "/api/events", json=payload, headers={**admin_headers, "X-Forwarded-For": "203.0.113.5, 127.0.0.1"}
        )
        assert allowed_ip.status_code == 201

        allowed_cidr = client.post(
            "/api/events",
            json={**payload, "code": "IP-2"},
            headers={**admin_headers, "X-Forwarded-For": "10.42.0.9"},
        )
        assert allowed_cidr.status_code == 201
    finally:
        get_settings.cache_clear()


def test_security_headers_are_set_on_auth_and_api_responses(client, user):
    res = client.post("/api/auth/login", json={"email": user.email, "password": "Password123!"})
    assert res.status_code == 200
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert res.headers["cache-control"] == "no-store"


# ------------------------------------------------------- Scenario 3: IP & user rate limiting
def test_rate_limit_blocks_login_bombardment_from_same_ip(client, user, monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MIN", "3")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_ACCOUNT_PER_MIN", "20")
    try:
        attacker_ip = {"X-Forwarded-For": "198.51.100.10"}
        for _ in range(3):
            r = client.post("/api/auth/login", json={"email": user.email, "password": "wrong"}, headers=attacker_ip)
            assert r.status_code == 401

        blocked = client.post("/api/auth/login", json={"email": user.email, "password": "wrong"}, headers=attacker_ip)
        assert blocked.status_code == 429
        assert int(blocked.headers["retry-after"]) >= 1

        # Legitimate user from another IP is not blocked.
        ok = client.post(
            "/api/auth/login",
            json={"email": user.email, "password": "Password123!"},
            headers={"X-Forwarded-For": "198.51.100.20"},
        )
        assert ok.status_code == 200
    finally:
        get_settings.cache_clear()


def test_rate_limit_blocks_distributed_brute_force_against_same_account(client, user, monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MIN", "50")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_ACCOUNT_PER_MIN", "3")
    try:
        for i in range(3):
            r = client.post(
                "/api/auth/login",
                json={"email": user.email, "password": "wrong"},
                headers={"X-Forwarded-For": f"198.51.100.{i + 1}"},
            )
            assert r.status_code == 401

        blocked = client.post(
            "/api/auth/login",
            json={"email": user.email, "password": "Password123!"},
            headers={"X-Forwarded-For": "198.51.100.99"},
        )
        assert blocked.status_code == 429
    finally:
        get_settings.cache_clear()


def test_rate_limit_blocks_authenticated_user_and_ip_api_flood(client, make_user, monkeypatch):
    from app.config import get_settings
    from tests.conftest import auth_header

    u1 = make_user(email="flood1@example.com")
    u2 = make_user(email="flood2@example.com")
    h1 = auth_header(u1)
    h2 = auth_header(u2)

    get_settings.cache_clear()
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_USER_PER_MIN", "3")
    monkeypatch.setenv("RATE_LIMIT_IP_PER_MIN", "5")
    try:
        for _ in range(3):
            assert client.get("/api/events", headers={**h1, "X-Forwarded-For": "203.0.113.9"}).status_code == 200

        # 4th request from user 1 hits the per-user cap (3/min) and uses IP slot 4/5.
        user_limited = client.get("/api/events", headers={**h1, "X-Forwarded-For": "203.0.113.9"})
        assert user_limited.status_code == 429

        # User 2 from the same IP has 1 slot left under IP limit (5/min), then hits the IP cap.
        assert client.get("/api/events", headers={**h2, "X-Forwarded-For": "203.0.113.9"}).status_code == 200
        ip_limited = client.get("/api/events", headers={**h2, "X-Forwarded-For": "203.0.113.9"})
        assert ip_limited.status_code == 429
        # User 2 from a different IP is still allowed.
        assert client.get("/api/events", headers={**h2, "X-Forwarded-For": "203.0.113.10"}).status_code == 200
    finally:
        get_settings.cache_clear()


def test_rate_limit_window_resets_after_expiry(session_factory, monkeypatch):
    import pytest

    from app.config import get_settings
    from app.exceptions import RateLimitError
    from app.rate_limit import enforce_rate_limit

    get_settings.cache_clear()
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    current = [now_utc()]
    try:
        with session_factory() as session:
            enforce_rate_limit(session, "test:bucket", limit=2, window_seconds=60, clock=lambda: current[0])
            enforce_rate_limit(session, "test:bucket", limit=2, window_seconds=60, clock=lambda: current[0])
            with pytest.raises(RateLimitError):
                enforce_rate_limit(session, "test:bucket", limit=2, window_seconds=60, clock=lambda: current[0])

            current[0] = current[0] + timedelta(seconds=61)
            enforce_rate_limit(session, "test:bucket", limit=2, window_seconds=60, clock=lambda: current[0])
    finally:
        get_settings.cache_clear()
