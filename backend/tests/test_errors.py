"""Health check and error-response format."""
from app.config import get_settings


def test_health_endpoint_is_public(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_validation_errors_have_a_readable_detail_and_a_structured_list(client, user_headers, make_event):
    event = make_event()
    response = client.post(f"/api/events/{event.id}/book", json={"tickets": 0}, headers=user_headers)
    assert response.status_code == 422
    body = response.json()
    assert isinstance(body["detail"], str)
    assert "tickets" in body["detail"]
    assert "greater than or equal to 1" in body["detail"]
    assert body["errors"][0]["loc"][-1] == "tickets"


def test_custom_validator_messages_drop_the_pydantic_prefix(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "a@example.com", "full_name": "A", "password": "x" * 30 + "é" * 30},
    )
    assert response.status_code == 422
    assert "Value error," not in response.json()["detail"]


def test_unknown_route_returns_404(client):
    assert client.get("/api/nope").status_code == 404


def test_cors_allows_the_configured_frontend_origin(client):
    origin = get_settings().cors_origins[0]
    response = client.options(
        "/api/events",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )
    assert response.headers["access-control-allow-origin"] == origin
