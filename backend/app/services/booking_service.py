"""Booking use-cases."""
from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.clock import utcnow
from app.exceptions import BusinessRuleError, NotFoundError, PermissionDeniedError
from app.models import Booking, BookingStatus, Event, User


class BookingService:
    """Books tickets for events."""

    def __init__(self, db: Session, clock=utcnow) -> None:
        self.db = db
        self.clock = clock

    def book(self, user: User, event_id: int, tickets: int) -> Booking:
        event = self.db.get(Event, event_id)
        if event is None:
            raise NotFoundError("Event not found")
        now = self.clock()
        if event.starts_at <= now:
            raise BusinessRuleError("This event has already started and can no longer be booked")
        if event.seats_available == 0:
            raise BusinessRuleError("This event is sold out")
        if tickets > event.seats_available:
            raise BusinessRuleError(f"Only {event.seats_available} seat(s) left for this event")

        # Reserve seats with one conditional UPDATE: the database re-checks
        # capacity atomically, so concurrent buyers can never oversell.
        reserved = self.db.execute(
            update(Event)
            .where(Event.id == event.id, Event.seats_available >= tickets)
            .values(seats_available=Event.seats_available - tickets),
            execution_options={"synchronize_session": False},
        ).rowcount
        if reserved == 0:
            self.db.rollback()
            raise BusinessRuleError("Those seats were just taken by another buyer. Please refresh and try again")

        booking = Booking(
            user_id=user.id,
            event=event,
            tickets=tickets,
            total_price=event.ticket_price * tickets,
            booked_at=now,
            status=BookingStatus.CONFIRMED.value,
        )
        self.db.add(booking)
        self.db.commit()
        self.db.refresh(event)  # expose the new seat count to the caller
        return booking

    def list_for_user(self, user: User, limit: int = 100, offset: int = 0) -> list[Booking]:
        """The user's bookings (including cancelled ones), newest first."""
        stmt = (
            select(Booking)
            .options(joinedload(Booking.event))
            .where(Booking.user_id == user.id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).unique())

    def cancel(self, user: User, booking_id: int) -> Booking:
        """Cancel the user's own booking before the event starts and free its seats."""
        booking = self.db.get(Booking, booking_id)
        if booking is None:
            raise NotFoundError("Booking not found")
        if booking.user_id != user.id:
            raise PermissionDeniedError("You can only cancel your own bookings")
        if booking.status == BookingStatus.CANCELLED:
            raise BusinessRuleError("This booking has already been cancelled")
        now = self.clock()
        if booking.event.starts_at <= now:
            raise BusinessRuleError("This booking can no longer be cancelled because the event has started")

        # Claim the cancellation first (only one concurrent request can win),
        # then return exactly this booking's tickets to the event.
        claimed = self.db.execute(
            update(Booking)
            .where(Booking.id == booking.id, Booking.status == BookingStatus.CONFIRMED)
            .values(status=BookingStatus.CANCELLED.value, cancelled_at=now),
            execution_options={"synchronize_session": False},
        ).rowcount
        if claimed == 0:
            self.db.rollback()
            raise BusinessRuleError("This booking has already been cancelled")
        self.db.execute(
            update(Event)
            .where(Event.id == booking.event_id)
            .values(seats_available=Event.seats_available + booking.tickets),
            execution_options={"synchronize_session": False},
        )
        self.db.commit()
        self.db.refresh(booking)
        self.db.refresh(booking.event)
        return booking
