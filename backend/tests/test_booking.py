"""API tests for POST /api/events/:id/book."""
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from app.models import Booking
from tests.conftest import auth_header, now_utc


def book(client, event_id, headers, tickets=1):
    return client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)


def seats_left(client, event_id, headers):
    return client.get(f"/api/events/{event_id}", headers=headers).json()["seats_available"]


def bookings_in_db(session_factory):
    with session_factory() as session:
        return session.query(Booking).all()


def test_booking_returns_a_confirmed_booking_record(client, user, user_headers, make_event):
    event = make_event(ticket_price=Decimal("50.00"), seats_available=10)
    response = book(client, event.id, user_headers, tickets=2)
    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == user.id
    assert body["tickets"] == 2
    assert body["total_price"] == 100.0
    assert body["status"] == "confirmed"
    assert body["event"]["id"] == event.id
    booked_at = datetime.fromisoformat(body["booked_at"])
    assert abs(now_utc() - booked_at) < timedelta(seconds=30)


def test_booking_decreases_available_seats_by_ticket_count(client, user_headers, make_event):
    event = make_event(seats_available=10)
    book(client, event.id, user_headers, tickets=3)
    assert seats_left(client, event.id, user_headers) == 7


def test_booking_is_persisted_with_all_required_fields(client, user, user_headers, make_event, session_factory):
    event = make_event(ticket_price=Decimal("19.99"))
    book(client, event.id, user_headers, tickets=3)
    (stored,) = bookings_in_db(session_factory)
    assert stored.user_id == user.id
    assert stored.event_id == event.id
    assert stored.tickets == 3
    assert stored.total_price == Decimal("59.97")  # exact decimal arithmetic
    assert stored.status == "confirmed"
    assert stored.booked_at is not None


def test_total_price_is_frozen_at_booking_time(client, admin_headers, user_headers, make_event, session_factory):
    event = make_event(ticket_price=Decimal("20.00"))
    book(client, event.id, user_headers, tickets=2)
    client.put(f"/api/events/{event.id}", json={"ticket_price": 99}, headers=admin_headers)
    (stored,) = bookings_in_db(session_factory)
    assert stored.total_price == Decimal("40.00")


def test_booking_all_remaining_seats_sells_the_event_out(client, user_headers, make_event):
    event = make_event(seats_available=3)
    assert book(client, event.id, user_headers, tickets=3).status_code == 201
    assert seats_left(client, event.id, user_headers) == 0
    response = book(client, event.id, user_headers, tickets=1)
    assert response.status_code == 400
    assert "sold out" in response.json()["detail"].lower()


def test_booking_more_than_available_is_rejected_and_changes_nothing(client, user_headers, make_event, session_factory):
    event = make_event(seats_available=5)
    response = book(client, event.id, user_headers, tickets=6)
    assert response.status_code == 400
    assert "5" in response.json()["detail"]
    assert seats_left(client, event.id, user_headers) == 5
    assert bookings_in_db(session_factory) == []


@pytest.mark.parametrize("tickets", [0, -1, 1.5, "2", True, None])
def test_invalid_ticket_counts_are_rejected_and_change_nothing(client, user_headers, make_event, session_factory, tickets):
    event = make_event(seats_available=10)
    response = client.post(f"/api/events/{event.id}/book", json={"tickets": tickets}, headers=user_headers)
    assert response.status_code == 422
    assert seats_left(client, event.id, user_headers) == 10
    assert bookings_in_db(session_factory) == []


def test_missing_ticket_count_is_rejected(client, user_headers, make_event):
    event = make_event()
    assert client.post(f"/api/events/{event.id}/book", json={}, headers=user_headers).status_code == 422


def test_past_events_cannot_be_booked(client, user_headers, make_event, session_factory):
    event = make_event(starts_at=now_utc() - timedelta(minutes=1), seats_available=10)
    response = book(client, event.id, user_headers)
    assert response.status_code == 400
    assert "already started" in response.json()["detail"]
    assert bookings_in_db(session_factory) == []
    with session_factory() as session:
        assert session.get(type(event), event.id).seats_available == 10


def test_booking_requires_authentication(client, make_event):
    event = make_event()
    assert client.post(f"/api/events/{event.id}/book", json={"tickets": 1}).status_code == 401


def test_booking_unknown_event_returns_404(client, user_headers):
    assert book(client, 9999, user_headers).status_code == 404


def test_several_users_draw_down_the_same_seats(client, make_user, make_event):
    event = make_event(seats_available=5)
    alice, bob = make_user(), make_user()
    assert book(client, event.id, auth_header(alice), tickets=3).status_code == 201
    assert book(client, event.id, auth_header(bob), tickets=2).status_code == 201
    assert book(client, event.id, auth_header(bob), tickets=1).status_code == 400
    assert seats_left(client, event.id, auth_header(alice)) == 0


def test_deleting_an_event_removes_its_bookings(client, admin_headers, user_headers, make_event, session_factory):
    event = make_event()
    book(client, event.id, user_headers)
    assert client.delete(f"/api/events/{event.id}", headers=admin_headers).status_code == 204
    assert bookings_in_db(session_factory) == []


def test_booking_cannot_oversell_when_seats_change_after_the_read(session_factory, make_event, user):
    """A stale read must never let the seat count go wrong (check-then-act race)."""
    from sqlalchemy import update

    from app.exceptions import BusinessRuleError
    from app.models import Event
    from app.services.booking_service import BookingService

    event = make_event(seats_available=5)
    with session_factory() as session:
        stale = session.get(Event, event.id)  # keep a reference so the identity map serves it again
        assert stale.seats_available == 5
        with session_factory() as other:  # meanwhile someone else books 4 of them
            other.execute(update(Event).where(Event.id == event.id).values(seats_available=1))
            other.commit()
        with pytest.raises(BusinessRuleError):
            BookingService(session).book(user, event.id, 3)
    with session_factory() as session:
        assert session.get(Event, event.id).seats_available == 1
    assert bookings_in_db(session_factory) == []
