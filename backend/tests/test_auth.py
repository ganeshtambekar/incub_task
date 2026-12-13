"""API tests for registration, login and token-protected access."""
import pytest

from app.models import User
from app.security import create_access_token, verify_password
from tests.conftest import DEFAULT_PASSWORD

REGISTER = "/api/auth/register"
LOGIN = "/api/auth/login"
ME = "/api/auth/me"


def payload(**overrides):
    base = {"email": "alice@example.com", "full_name": "Alice Doe", "password": "Str0ng-pass"}
    return {**base, **overrides}


# ---------------------------------------------------------------- registration
def test_register_creates_a_regular_user(client):
    response = client.post(REGISTER, json=payload())
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "alice@example.com"
    assert body["full_name"] == "Alice Doe"
    assert body["role"] == "user"
    assert isinstance(body["id"], int)
    assert "password" not in body and "hashed_password" not in body


def test_register_stores_only_a_hash(client, session_factory):
    client.post(REGISTER, json=payload())
    with session_factory() as session:
        stored = session.query(User).one()
    assert stored.hashed_password != "Str0ng-pass"
    assert verify_password("Str0ng-pass", stored.hashed_password)


def test_register_rejects_duplicate_email(client):
    client.post(REGISTER, json=payload())
    response = client.post(REGISTER, json=payload(full_name="Someone Else"))
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_register_treats_email_case_insensitively(client):
    client.post(REGISTER, json=payload(email="Alice@Example.com"))
    response = client.post(REGISTER, json=payload(email="alice@example.COM"))
    assert response.status_code == 409


def test_register_normalises_email_to_lowercase(client):
    response = client.post(REGISTER, json=payload(email="Alice@Example.com"))
    assert response.json()["email"] == "alice@example.com"


@pytest.mark.parametrize(
    "bad",
    [
        {"password": "short"},
        {"password": "x" * 80},
        {"email": "not-an-email"},
        {"full_name": "   "},
        {"full_name": ""},
    ],
)
def test_register_rejects_invalid_input(client, bad):
    assert client.post(REGISTER, json=payload(**bad)).status_code == 422


def test_register_rejects_missing_fields(client):
    assert client.post(REGISTER, json={"email": "a@example.com"}).status_code == 422


def test_register_cannot_self_assign_admin_role(client):
    response = client.post(REGISTER, json=payload(role="admin"))
    assert response.status_code == 201
    assert response.json()["role"] == "user"


# ----------------------------------------------------------------------- login
def test_login_returns_bearer_token_and_user(client, user):
    response = client.post(LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == user.email
    assert body["user"]["role"] == "user"


def test_login_email_is_case_insensitive(client, user):
    response = client.post(LOGIN, json={"email": user.email.upper(), "password": DEFAULT_PASSWORD})
    assert response.status_code == 200


def test_login_rejects_wrong_password(client, user):
    response = client.post(LOGIN, json={"email": user.email, "password": "wrong-password"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_rejects_unknown_email_with_same_message(client):
    response = client.post(LOGIN, json={"email": "ghost@example.com", "password": "whatever123"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_token_from_login_unlocks_protected_endpoint(client, user):
    token = client.post(LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD}).json()["access_token"]
    response = client.get(ME, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == user.email


# ------------------------------------------------------- token-protected access
def test_protected_endpoint_requires_token(client):
    response = client.get(ME)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_protected_endpoint_rejects_malformed_token(client):
    response = client.get(ME, headers={"Authorization": "Bearer not.a.jwt"})
    assert response.status_code == 401


def test_protected_endpoint_rejects_expired_token(client, expired_headers):
    assert client.get(ME, headers=expired_headers).status_code == 401


def test_protected_endpoint_rejects_token_of_deleted_user(client):
    token = create_access_token(9999)
    assert client.get(ME, headers={"Authorization": f"Bearer {token}"}).status_code == 401
