"""API tests for creating, listing, reading, updating and deleting events."""
from datetime import timedelta

import pytest

from tests.conftest import now_utc

EVENTS = "/api/events"


def new_event(**overrides):
    body = {
        "code": "CONC-001",
        "name": "Rock Night",
        "venue": "Grand Arena",
        "category": "concert",
        "starts_at": (now_utc() + timedelta(days=10)).isoformat(),
        "ticket_price": 49.5,
        "seats_available": 120,
    }
    return {**body, **overrides}


# ---------------------------------------------------------------------- create
def test_admin_can_create_event(client, admin_headers):
    response = client.post(EVENTS, json=new_event(), headers=admin_headers)
    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["code"] == "CONC-001"
    assert body["name"] == "Rock Night"
    assert body["venue"] == "Grand Arena"
    assert body["category"] == "concert"
    assert body["ticket_price"] == 49.5
    assert body["seats_available"] == 120
    assert body["starts_at"].endswith(("Z", "+00:00"))


def test_event_code_is_trimmed_and_upper_cased(client, admin_headers):
    response = client.post(EVENTS, json=new_event(code="  conc-002 "), headers=admin_headers)
    assert response.json()["code"] == "CONC-002"


def test_create_requires_authentication(client):
    assert client.post(EVENTS, json=new_event()).status_code == 401


def test_regular_user_cannot_create_event(client, user_headers):
    response = client.post(EVENTS, json=new_event(), headers=user_headers)
    assert response.status_code == 403


def test_duplicate_event_code_is_rejected(client, admin_headers):
    client.post(EVENTS, json=new_event(), headers=admin_headers)
    response = client.post(EVENTS, json=new_event(name="Another"), headers=admin_headers)
    assert response.status_code == 409
    assert "CONC-001" in response.json()["detail"]


def test_duplicate_code_check_ignores_case(client, admin_headers):
    client.post(EVENTS, json=new_event(code="ABC-1"), headers=admin_headers)
    response = client.post(EVENTS, json=new_event(code="abc-1"), headers=admin_headers)
    assert response.status_code == 409


@pytest.mark.parametrize(
    "bad",
    [
        {"ticket_price": -1},
        {"ticket_price": 10.999},
        {"seats_available": -5},
        {"seats_available": 2.5},
        {"category": "karaoke"},
        {"name": "   "},
        {"venue": ""},
        {"code": "has space"},
        {"starts_at": "next friday"},
    ],
)
def test_create_rejects_invalid_input(client, admin_headers, bad):
    response = client.post(EVENTS, json=new_event(**bad), headers=admin_headers)
    assert response.status_code == 422


def test_create_rejects_missing_fields(client, admin_headers):
    assert client.post(EVENTS, json={"name": "Only a name"}, headers=admin_headers).status_code == 422


# ------------------------------------------------------------------------ read
def test_list_requires_authentication(client):
    assert client.get(EVENTS).status_code == 401


def test_list_is_empty_when_no_events(client, user_headers):
    assert client.get(EVENTS, headers=user_headers).json() == []


def test_list_returns_only_upcoming_events_in_date_order(client, user_headers, make_event):
    later = make_event(name="Later", starts_at=now_utc() + timedelta(days=20))
    sooner = make_event(name="Sooner", starts_at=now_utc() + timedelta(days=2))
    make_event(name="Already over", starts_at=now_utc() - timedelta(days=1))
    response = client.get(EVENTS, headers=user_headers)
    assert response.status_code == 200
    assert [e["id"] for e in response.json()] == [sooner.id, later.id]


def test_list_keeps_sold_out_upcoming_events(client, user_headers, make_event):
    sold_out = make_event(seats_available=0)
    ids = [e["id"] for e in client.get(EVENTS, headers=user_headers).json()]
    assert sold_out.id in ids


def test_get_single_event(client, user_headers, make_event):
    event = make_event(name="Jazz Evening")
    response = client.get(f"{EVENTS}/{event.id}", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Jazz Evening"


def test_get_unknown_event_returns_404(client, user_headers):
    response = client.get(f"{EVENTS}/9999", headers=user_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


# ---------------------------------------------------------------------- update
def test_admin_can_update_event_details(client, admin_headers, make_event):
    event = make_event(name="Old name", ticket_price=10)
    response = client.put(
        f"{EVENTS}/{event.id}",
        json={"name": "New name", "ticket_price": 25.25, "category": "theatre"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "New name"
    assert body["ticket_price"] == 25.25
    assert body["category"] == "theatre"
    assert body["venue"] == event.venue  # untouched fields stay as they were


def test_update_may_keep_the_events_own_code(client, admin_headers, make_event):
    event = make_event(code="KEEP-1")
    response = client.put(f"{EVENTS}/{event.id}", json={"code": "keep-1", "name": "Renamed"}, headers=admin_headers)
    assert response.status_code == 200


def test_update_to_a_code_used_by_another_event_is_rejected(client, admin_headers, make_event):
    make_event(code="TAKEN-1")
    other = make_event(code="FREE-1")
    response = client.put(f"{EVENTS}/{other.id}", json={"code": "TAKEN-1"}, headers=admin_headers)
    assert response.status_code == 409
    assert "TAKEN-1" in response.json()["detail"]


def test_update_cannot_change_seats(client, admin_headers, make_event):
    event = make_event(seats_available=40)
    response = client.put(f"{EVENTS}/{event.id}", json={"seats_available": 999}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["seats_available"] == 40


def test_update_rejects_null_and_invalid_values(client, admin_headers, make_event):
    event = make_event()
    assert client.put(f"{EVENTS}/{event.id}", json={"name": None}, headers=admin_headers).status_code == 422
    assert client.put(f"{EVENTS}/{event.id}", json={"ticket_price": -3}, headers=admin_headers).status_code == 422


def test_regular_user_cannot_update(client, user_headers, make_event):
    event = make_event()
    assert client.put(f"{EVENTS}/{event.id}", json={"name": "x"}, headers=user_headers).status_code == 403


def test_update_requires_authentication(client, make_event):
    event = make_event()
    assert client.put(f"{EVENTS}/{event.id}", json={"name": "x"}).status_code == 401


def test_update_unknown_event_returns_404(client, admin_headers):
    assert client.put(f"{EVENTS}/9999", json={"name": "x"}, headers=admin_headers).status_code == 404


# ---------------------------------------------------------------------- delete
def test_admin_can_delete_event(client, admin_headers, make_event):
    event = make_event()
    assert client.delete(f"{EVENTS}/{event.id}", headers=admin_headers).status_code == 204
    assert client.get(f"{EVENTS}/{event.id}", headers=admin_headers).status_code == 404


def test_regular_user_cannot_delete(client, user_headers, make_event):
    event = make_event()
    assert client.delete(f"{EVENTS}/{event.id}", headers=user_headers).status_code == 403


def test_delete_requires_authentication(client, make_event):
    event = make_event()
    assert client.delete(f"{EVENTS}/{event.id}").status_code == 401


def test_delete_unknown_event_returns_404(client, admin_headers):
    assert client.delete(f"{EVENTS}/9999", headers=admin_headers).status_code == 404
