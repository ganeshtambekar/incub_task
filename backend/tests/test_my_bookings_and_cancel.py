"""API tests for GET /api/bookings/me and POST /api/bookings/:id/cancel."""
from datetime import timedelta

from tests.conftest import auth_header, now_utc

ME = "/api/bookings/me"


def cancel_url(booking_id):
    return f"/api/bookings/{booking_id}/cancel"


def book(client, event_id, headers, tickets=1):
    response = client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def seats_left(client, event_id, headers):
    return client.get(f"/api/events/{event_id}", headers=headers).json()["seats_available"]


# ------------------------------------------------------------------ my bookings
def test_my_bookings_requires_authentication(client):
    assert client.get(ME).status_code == 401


def test_my_bookings_is_empty_for_new_user(client, user_headers):
    assert client.get(ME, headers=user_headers).json() == []


def test_my_bookings_lists_only_my_bookings_newest_first_with_event_details(client, make_user, make_event, make_booking):
    me, someone_else = make_user(), make_user()
    first, second = make_event(name="First"), make_event(name="Second")
    old = make_booking(me, first, booked_at=now_utc() - timedelta(days=2))
    new = make_booking(me, second, tickets=2)
    make_booking(someone_else, first)
    response = client_get(client, me)
    assert [b["id"] for b in response] == [new.id, old.id]
    assert response[0]["event"]["name"] == "Second"
    assert response[0]["tickets"] == 2
    assert response[0]["total_price"] == 100.0
    assert response[0]["status"] == "confirmed"


def client_get(client, user):
    response = client.get(ME, headers=auth_header(user))
    assert response.status_code == 200
    return response.json()


def test_my_bookings_includes_cancelled_ones(client, user, user_headers, make_event):
    event = make_event()
    booking = book(client, event.id, user_headers)
    client.post(cancel_url(booking["id"]), headers=user_headers)
    (listed,) = client.get(ME, headers=user_headers).json()
    assert listed["status"] == "cancelled"


# ----------------------------------------------------------------------- cancel
def test_cancel_marks_booking_cancelled_and_returns_tickets(client, user_headers, make_event):
    event = make_event(seats_available=10)
    booking = book(client, event.id, user_headers, tickets=3)
    assert seats_left(client, event.id, user_headers) == 7
    response = client.post(cancel_url(booking["id"]), headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "cancelled"
    assert body["cancelled_at"] is not None
    assert seats_left(client, event.id, user_headers) == 10


def test_cancel_only_returns_that_bookings_tickets(client, user_headers, make_event):
    event = make_event(seats_available=10)
    keep = book(client, event.id, user_headers, tickets=2)
    drop = book(client, event.id, user_headers, tickets=4)
    client.post(cancel_url(drop["id"]), headers=user_headers)
    assert seats_left(client, event.id, user_headers) == 8
    assert keep["status"] == "confirmed"


def test_a_booking_cannot_be_cancelled_twice(client, user_headers, make_event):
    event = make_event(seats_available=10)
    booking = book(client, event.id, user_headers, tickets=3)
    client.post(cancel_url(booking["id"]), headers=user_headers)
    response = client.post(cancel_url(booking["id"]), headers=user_headers)
    assert response.status_code == 400
    assert "already been cancelled" in response.json()["detail"]
    assert seats_left(client, event.id, user_headers) == 10  # not returned a second time


def test_only_the_booking_owner_can_cancel(client, user_headers, make_user, make_event):
    event = make_event(seats_available=10)
    booking = book(client, event.id, user_headers, tickets=2)
    intruder = auth_header(make_user())
    response = client.post(cancel_url(booking["id"]), headers=intruder)
    assert response.status_code == 403
    assert seats_left(client, event.id, user_headers) == 8
    assert client.get(ME, headers=user_headers).json()[0]["status"] == "confirmed"


def test_even_an_admin_cannot_cancel_someone_elses_booking(client, user_headers, admin_headers, make_event):
    event = make_event()
    booking = book(client, event.id, user_headers)
    assert client.post(cancel_url(booking["id"]), headers=admin_headers).status_code == 403


def test_cancel_requires_authentication(client, user_headers, make_event):
    booking = book(client, make_event().id, user_headers)
    assert client.post(cancel_url(booking["id"])).status_code == 401


def test_cancel_unknown_booking_returns_404(client, user_headers):
    assert client.post(cancel_url(9999), headers=user_headers).status_code == 404


def test_cannot_cancel_once_the_event_has_started(client, user, user_headers, make_event, make_booking):
    event = make_event(starts_at=now_utc() - timedelta(minutes=5), seats_available=10)
    booking = make_booking(user, event, tickets=2)
    response = client.post(cancel_url(booking.id), headers=user_headers)
    assert response.status_code == 400
    assert "started" in response.json()["detail"]
    assert client.get(ME, headers=user_headers).json()[0]["status"] == "confirmed"


def test_cancelled_seats_can_be_booked_again(client, user_headers, make_user, make_event):
    event = make_event(seats_available=2)
    booking = book(client, event.id, user_headers, tickets=2)
    client.post(cancel_url(booking["id"]), headers=user_headers)
    other = auth_header(make_user())
    assert client.post(f"/api/events/{event.id}/book", json={"tickets": 2}, headers=other).status_code == 201
