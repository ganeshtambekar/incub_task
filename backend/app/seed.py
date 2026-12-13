"""Bootstrap data: an admin account and a handful of demo events.

Run with ``python -m app.seed`` (credentials come from ADMIN_EMAIL / ADMIN_PASSWORD,
with development defaults). Safe to run repeatedly.
"""
import os
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clock import utcnow
from app.models import Event, Role, User
from app.schemas.auth import RegisterRequest
from app.services.auth_service import AuthService

# (code, name, venue, category, days from now, hour (UTC), price, seats)
_SAMPLE_EVENTS = [
    ("CONC-AURORA", "Aurora Live: Arena Tour", "Skyline Arena, Mumbai", "concert", 6, 19, "1499.00", 240),
    ("CONC-JAZZ", "Midnight Jazz on the Terrace", "Blue Note Terrace, Pune", "concert", 12, 20, "599.50", 80),
    ("CONF-DEVX", "DevX Summit 2027", "Convention Centre, Bengaluru", "conference", 20, 4, "4999.00", 400),
    ("CONF-AIDAY", "Applied AI Day", "Tech Park Auditorium, Hyderabad", "conference", 33, 5, "2499.00", 150),
    ("SPRT-DERBY", "City Derby: FC Nagpur vs United", "Vidarbha Stadium, Nagpur", "sports", 9, 13, "499.00", 600),
    ("SPRT-MARATHON", "Sunrise 10K Fun Run", "Futala Lake, Nagpur", "sports", 27, 0, "0.00", 1000),
    ("THEA-HAMLET", "Hamlet — a modern retelling", "Royal Opera House, Mumbai", "theatre", 15, 14, "1200.00", 120),
    ("THEA-IMPROV", "Improv Night: No Script, No Mercy", "The Black Box, Delhi", "theatre", 4, 15, "350.00", 60),
    ("OTHR-FOOD", "Street Food Carnival", "Riverfront Grounds, Ahmedabad", "other", 18, 11, "199.00", 500),
]


def seed_database(
    db: Session,
    admin_email: str,
    admin_password: str,
    admin_name: str = "Site Admin",
    sample_events: bool = True,
) -> None:
    """Create the admin (if missing) and, when no events exist yet, the demo events."""
    admin_email = admin_email.lower()
    if db.scalar(select(User.id).where(User.email == admin_email)) is None:
        AuthService(db).register(
            RegisterRequest(email=admin_email, full_name=admin_name, password=admin_password),
            role=Role.ADMIN,
        )

    if sample_events and db.scalar(select(func.count()).select_from(Event)) == 0:
        today = utcnow().replace(minute=0, second=0, microsecond=0)
        for code, name, venue, category, days, hour, price, seats in _SAMPLE_EVENTS:
            starts_at = (today + timedelta(days=days)).replace(hour=hour)
            db.add(
                Event(
                    code=code,
                    name=name,
                    venue=venue,
                    category=category,
                    starts_at=starts_at,
                    ticket_price=Decimal(price),
                    seats_available=seats,
                )
            )
        db.commit()


def main() -> None:  # pragma: no cover - thin CLI wrapper
    from app.database import SessionLocal, init_db

    init_db()
    email = os.getenv("ADMIN_EMAIL", "admin@example.com")
    password = os.getenv("ADMIN_PASSWORD", "Admin@12345")
    with SessionLocal() as session:
        seed_database(session, admin_email=email, admin_password=password)
    print(f"Seeded. Admin login: {email} / {password}")


if __name__ == "__main__":  # pragma: no cover
    main()
