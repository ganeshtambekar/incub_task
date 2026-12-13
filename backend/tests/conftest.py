"""Shared pytest fixtures.

Environment variables are set *before* the application is imported so the
cached settings pick up fast, test-friendly values.
"""
import os

os.environ.setdefault("BCRYPT_ROUNDS", "4")  # keep password hashing fast in tests
os.environ.setdefault("SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")  # opt-in per rate-limit test

# Imports below intentionally come after the environment set-up above.
import itertools  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
from decimal import Decimal  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.database import Base, get_db, make_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Booking, Event, Role, User  # noqa: E402
from app.security import create_access_token, hash_password  # noqa: E402

DEFAULT_PASSWORD = "Password123!"
_DEFAULT_PASSWORD_HASH = hash_password(DEFAULT_PASSWORD)  # hash once; bcrypt is slow by design


@pytest.fixture
def session_factory(tmp_path):
    """A fresh on-disk SQLite database per test (never in-memory)."""
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def client(session_factory):
    """API client wired to the per-test database."""
    app = create_app()

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


@pytest.fixture
def make_user(session_factory):
    """Factory that inserts a user straight into the database."""
    counter = itertools.count(1)

    def _make(role: Role = Role.USER, email: str | None = None, full_name: str = "Test User") -> User:
        with session_factory() as session:
            user = User(
                email=email or f"user{next(counter)}@example.com",
                full_name=full_name,
                hashed_password=_DEFAULT_PASSWORD_HASH,
                role=role,
            )
            session.add(user)
            session.commit()
            return user

    return _make


def auth_header(user: User) -> dict[str, str]:
    """Authorization header carrying a valid token for ``user``."""
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def user(make_user):
    return make_user(Role.USER)


@pytest.fixture
def admin(make_user):
    return make_user(Role.ADMIN, email="admin@example.com", full_name="Admin")


@pytest.fixture
def user_headers(user):
    return auth_header(user)


@pytest.fixture
def admin_headers(admin):
    return auth_header(admin)


@pytest.fixture
def expired_headers(user):
    token = create_access_token(user.id, expires_delta=timedelta(seconds=-10))
    return {"Authorization": f"Bearer {token}"}


# ------------------------------------------------------------------- events
def now_utc() -> datetime:
    return datetime.now(timezone.utc)


@pytest.fixture
def make_event(session_factory):
    """Factory inserting an event straight into the database (past dates allowed)."""
    counter = itertools.count(1)

    def _make(**overrides) -> Event:
        number = next(counter)
        fields = {
            "code": f"EVT-{number:03d}",
            "name": f"Event {number}",
            "venue": "Grand Arena",
            "category": "concert",
            "starts_at": now_utc() + timedelta(days=7),
            "ticket_price": Decimal("50.00"),
            "seats_available": 100,
        }
        fields.update(overrides)
        with session_factory() as session:
            event = Event(**fields)
            session.add(event)
            session.commit()
            return event

    return _make


# ----------------------------------------------------------------- bookings
@pytest.fixture
def make_booking(session_factory):
    """Insert a booking row directly (no seat bookkeeping) for edge-case set-ups."""

    def _make(user: User, event: Event, tickets: int = 1, status: str = "confirmed", booked_at=None) -> Booking:
        with session_factory() as session:
            booking = Booking(
                user_id=user.id,
                event_id=event.id,
                tickets=tickets,
                total_price=event.ticket_price * tickets,
                status=status,
                booked_at=booked_at or now_utc(),
            )
            session.add(booking)
            session.commit()
            return booking

    return _make
