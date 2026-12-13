"""Event management use-cases."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy import ColumnElement, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clock import utcnow
from app.exceptions import ConflictError, InvalidInputError, NotFoundError
from app.models import Event
from app.schemas.events import EventCreate, EventUpdate


@dataclass(frozen=True)
class EventFilters:
    """Optional search criteria; every supplied filter must match (logical AND)."""

    q: str | None = None
    name: str | None = None
    venue: str | None = None
    category: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    include_past: bool = False


def _contains(column, text: str) -> ColumnElement[bool]:
    """Case-insensitive 'contains' with LIKE wildcards in ``text`` taken literally."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return column.ilike(f"%{escaped}%", escape="\\")


def _start_of_day(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


class EventService:
    """CRUD operations for events."""

    def __init__(self, db: Session, clock=utcnow) -> None:
        self.db = db
        self.clock = clock

    def create(self, data: EventCreate) -> Event:
        self._ensure_code_available(data.code)
        event = Event(**data.model_dump())
        self.db.add(event)
        self._commit()
        return event

    def get(self, event_id: int) -> Event:
        event = self.db.get(Event, event_id)
        if event is None:
            raise NotFoundError("Event not found")
        return event

    def list_upcoming(self, limit: int = 100, offset: int = 0) -> list[Event]:
        stmt = (
            select(Event)
            .where(Event.starts_at > self.clock())
            .order_by(Event.starts_at, Event.id)
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def search(self, filters: EventFilters, limit: int = 100, offset: int = 0) -> list[Event]:
        """Return events matching ``filters``, soonest first."""
        if filters.min_price is not None and filters.max_price is not None and filters.min_price > filters.max_price:
            raise InvalidInputError("min_price cannot be greater than max_price")
        if filters.date_from is not None and filters.date_to is not None and filters.date_from > filters.date_to:
            raise InvalidInputError("date_from cannot be after date_to")

        conditions: list[ColumnElement[bool]] = []
        if not filters.include_past:
            conditions.append(Event.starts_at > self.clock())
        if filters.q:
            conditions.append(or_(*(_contains(col, filters.q) for col in (Event.name, Event.venue, Event.code))))
        if filters.name:
            conditions.append(_contains(Event.name, filters.name))
        if filters.venue:
            conditions.append(_contains(Event.venue, filters.venue))
        if filters.category:
            conditions.append(Event.category == filters.category)
        if filters.date_from is not None:
            conditions.append(Event.starts_at >= _start_of_day(filters.date_from))
        if filters.date_to is not None:  # inclusive of the whole end day
            conditions.append(Event.starts_at < _start_of_day(filters.date_to + timedelta(days=1)))
        if filters.min_price is not None:
            conditions.append(Event.ticket_price >= filters.min_price)
        if filters.max_price is not None:
            conditions.append(Event.ticket_price <= filters.max_price)

        stmt = select(Event).where(*conditions).order_by(Event.starts_at, Event.id).limit(limit).offset(offset)
        return list(self.db.scalars(stmt))

    def update(self, event_id: int, data: EventUpdate) -> Event:
        event = self.get(event_id)
        changes = data.model_dump(exclude_unset=True)
        if "code" in changes:
            self._ensure_code_available(changes["code"], exclude_id=event.id)
        for field, value in changes.items():
            setattr(event, field, value)
        self._commit()
        return event

    def add_seats(self, event_id: int, seats: int) -> Event:
        """Increase capacity atomically (a single UPDATE, safe under concurrency)."""
        event = self.get(event_id)
        self.db.execute(
            update(Event).where(Event.id == event.id).values(seats_available=Event.seats_available + seats),
            execution_options={"synchronize_session": False},
        )
        self.db.commit()
        self.db.refresh(event)
        return event

    def delete(self, event_id: int) -> None:
        self.db.delete(self.get(event_id))
        self.db.commit()

    def _ensure_code_available(self, code: str, exclude_id: int | None = None) -> None:
        """Raise ConflictError if another event already uses ``code``."""
        stmt = select(Event.id).where(Event.code == code)
        if exclude_id is not None:
            stmt = stmt.where(Event.id != exclude_id)
        if self.db.scalar(stmt) is not None:
            raise ConflictError(f"An event with code '{code}' already exists")

    def _commit(self) -> None:
        try:
            self.db.commit()
        except IntegrityError as exc:  # unique-code race between check and insert
            self.db.rollback()
            raise ConflictError("An event with this code already exists") from exc
