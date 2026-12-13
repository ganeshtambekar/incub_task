"""API tests for GET /api/events/search."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from tests.conftest import now_utc

SEARCH = "/api/events/search"


def ids(response):
    assert response.status_code == 200, response.text
    return [event["id"] for event in response.json()]


def at(day, hour=12, minute=0):
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc)


def test_search_requires_authentication(client):
    assert client.get(SEARCH).status_code == 401


def test_search_without_filters_lists_upcoming_events_only(client, user_headers, make_event):
    upcoming = make_event()
    make_event(starts_at=now_utc() - timedelta(days=2))
    assert ids(client.get(SEARCH, headers=user_headers)) == [upcoming.id]


def test_search_can_include_past_events(client, user_headers, make_event):
    past = make_event(starts_at=now_utc() - timedelta(days=2))
    upcoming = make_event()
    response = client.get(SEARCH, params={"include_past": True}, headers=user_headers)
    assert ids(response) == [past.id, upcoming.id]


def test_search_by_name_is_partial_and_case_insensitive(client, user_headers, make_event):
    match = make_event(name="Summer Jazz Festival")
    make_event(name="Tech Summit")
    assert ids(client.get(SEARCH, params={"name": "jazz"}, headers=user_headers)) == [match.id]


def test_search_by_venue(client, user_headers, make_event):
    match = make_event(venue="Royal Albert Hall")
    make_event(venue="City Stadium")
    assert ids(client.get(SEARCH, params={"venue": "albert"}, headers=user_headers)) == [match.id]


def test_search_by_category(client, user_headers, make_event):
    match = make_event(category="theatre")
    make_event(category="sports")
    assert ids(client.get(SEARCH, params={"category": "theatre"}, headers=user_headers)) == [match.id]


def test_search_by_date_range_includes_whole_end_day(client, user_headers, make_event):
    day = (now_utc() + timedelta(days=30)).date()
    before = make_event(starts_at=at(day - timedelta(days=1), 23, 59))
    start_of_day = make_event(starts_at=at(day, 0, 0))
    late_evening = make_event(starts_at=at(day, 23, 30))
    after = make_event(starts_at=at(day + timedelta(days=1), 0, 0))
    params = {"date_from": day.isoformat(), "date_to": day.isoformat()}
    found = ids(client.get(SEARCH, params=params, headers=user_headers))
    assert found == [start_of_day.id, late_evening.id]
    assert before.id not in found and after.id not in found


def test_search_with_only_one_date_bound(client, user_headers, make_event):
    day = (now_utc() + timedelta(days=30)).date()
    early = make_event(starts_at=at(day - timedelta(days=5)))
    late = make_event(starts_at=at(day + timedelta(days=5)))
    assert ids(client.get(SEARCH, params={"date_from": day.isoformat()}, headers=user_headers)) == [late.id]
    assert ids(client.get(SEARCH, params={"date_to": day.isoformat()}, headers=user_headers)) == [early.id]


def test_search_by_price_range_is_inclusive(client, user_headers, make_event):
    cheap = make_event(ticket_price=Decimal("10.00"))
    mid = make_event(ticket_price=Decimal("25.50"))
    top = make_event(ticket_price=Decimal("40.00"))
    make_event(ticket_price=Decimal("40.01"))
    make_event(ticket_price=Decimal("9.99"))
    response = client.get(SEARCH, params={"min_price": 10, "max_price": 40}, headers=user_headers)
    assert ids(response) == sorted([cheap.id, mid.id, top.id])


def test_search_with_only_one_price_bound(client, user_headers, make_event):
    cheap = make_event(ticket_price=Decimal("5.00"))
    pricey = make_event(ticket_price=Decimal("500.00"))
    assert ids(client.get(SEARCH, params={"max_price": 20}, headers=user_headers)) == [cheap.id]
    assert ids(client.get(SEARCH, params={"min_price": 100}, headers=user_headers)) == [pricey.id]


def test_search_free_events(client, user_headers, make_event):
    free = make_event(ticket_price=Decimal("0.00"))
    make_event(ticket_price=Decimal("1.00"))
    assert ids(client.get(SEARCH, params={"max_price": 0}, headers=user_headers)) == [free.id]


def test_search_combines_filters_with_and(client, user_headers, make_event):
    match = make_event(name="Rock Night", category="concert", venue="Arena", ticket_price=Decimal("30"))
    make_event(name="Rock Night", category="sports", venue="Arena", ticket_price=Decimal("30"))
    make_event(name="Rock Night", category="concert", venue="Arena", ticket_price=Decimal("300"))
    params = {"name": "rock", "category": "concert", "max_price": 100, "venue": "arena"}
    assert ids(client.get(SEARCH, params=params, headers=user_headers)) == [match.id]


def test_free_text_query_matches_name_venue_or_code(client, user_headers, make_event):
    by_name = make_event(name="Harbour Lights")
    by_venue = make_event(venue="Harbour Theatre")
    by_code = make_event(code="HARBOUR-9")
    make_event(name="Unrelated")
    found = ids(client.get(SEARCH, params={"q": "harbour"}, headers=user_headers))
    assert found == sorted([by_name.id, by_venue.id, by_code.id])


def test_search_treats_percent_and_underscore_literally(client, user_headers, make_event):
    literal = make_event(name="100% Live")
    make_event(name="1000 Live")
    assert ids(client.get(SEARCH, params={"name": "100%"}, headers=user_headers)) == [literal.id]


def test_search_with_no_match_returns_empty_list(client, user_headers, make_event):
    make_event()
    assert client.get(SEARCH, params={"name": "zzz"}, headers=user_headers).json() == []


def test_search_results_are_ordered_by_date(client, user_headers, make_event):
    later = make_event(starts_at=now_utc() + timedelta(days=9))
    sooner = make_event(starts_at=now_utc() + timedelta(days=3))
    assert ids(client.get(SEARCH, headers=user_headers)) == [sooner.id, later.id]


def test_search_rejects_inverted_price_range(client, user_headers):
    response = client.get(SEARCH, params={"min_price": 50, "max_price": 10}, headers=user_headers)
    assert response.status_code == 422
    assert "min_price" in response.json()["detail"]


def test_search_rejects_inverted_date_range(client, user_headers):
    params = {"date_from": "2030-05-02", "date_to": "2030-05-01"}
    response = client.get(SEARCH, params=params, headers=user_headers)
    assert response.status_code == 422
    assert "date_from" in response.json()["detail"]


def test_search_rejects_unknown_category_and_negative_price(client, user_headers):
    assert client.get(SEARCH, params={"category": "karaoke"}, headers=user_headers).status_code == 422
    assert client.get(SEARCH, params={"min_price": -1}, headers=user_headers).status_code == 422
