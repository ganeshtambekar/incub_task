"""API tests for POST /api/events/:id/add-seats (admin only)."""
import pytest


def url(event_id):
    return f"/api/events/{event_id}/add-seats"


def test_admin_can_add_seats(client, admin_headers, make_event):
    event = make_event(seats_available=100)
    response = client.post(url(event.id), json={"seats": 50}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["seats_available"] == 150
    assert response.json()["id"] == event.id


def test_adding_seats_reopens_a_sold_out_event(client, admin_headers, make_event):
    event = make_event(seats_available=0)
    response = client.post(url(event.id), json={"seats": 10}, headers=admin_headers)
    assert response.json()["seats_available"] == 10


def test_seats_accumulate_over_multiple_calls(client, admin_headers, make_event):
    event = make_event(seats_available=5)
    client.post(url(event.id), json={"seats": 5}, headers=admin_headers)
    response = client.post(url(event.id), json={"seats": 7}, headers=admin_headers)
    assert response.json()["seats_available"] == 17


def test_regular_user_cannot_add_seats(client, user_headers, make_event):
    event = make_event()
    assert client.post(url(event.id), json={"seats": 5}, headers=user_headers).status_code == 403


def test_add_seats_requires_authentication(client, make_event):
    event = make_event()
    assert client.post(url(event.id), json={"seats": 5}).status_code == 401


def test_add_seats_to_unknown_event_returns_404(client, admin_headers):
    assert client.post(url(9999), json={"seats": 5}, headers=admin_headers).status_code == 404


@pytest.mark.parametrize("bad", [{"seats": 0}, {"seats": -5}, {"seats": 2.5}, {"seats": "10"}, {"seats": True}, {"seats": 100001}, {}])
def test_add_seats_rejects_invalid_amounts_and_changes_nothing(client, admin_headers, make_event, bad):
    event = make_event(seats_available=100)
    assert client.post(url(event.id), json=bad, headers=admin_headers).status_code == 422
    assert client.get(f"/api/events/{event.id}", headers=admin_headers).json()["seats_available"] == 100
