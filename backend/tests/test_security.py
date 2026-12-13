"""Unit tests for password hashing and JWT helpers."""
from datetime import timedelta

import jwt
import pytest

from app.config import get_settings
from app.exceptions import AuthenticationError
from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_plaintext_and_verifies():
    hashed = hash_password("S3cret-pass")
    assert hashed != "S3cret-pass"
    assert verify_password("S3cret-pass", hashed) is True


def test_hashes_are_salted():
    assert hash_password("same-password") != hash_password("same-password")


def test_wrong_password_does_not_verify():
    assert verify_password("wrong", hash_password("right-password")) is False


def test_malformed_hash_does_not_verify():
    assert verify_password("anything", "not-a-bcrypt-hash") is False


def test_token_round_trip_returns_user_id():
    token = create_access_token(42)
    assert decode_access_token(token) == 42


def test_expired_token_is_rejected():
    token = create_access_token(1, expires_delta=timedelta(seconds=-5))
    with pytest.raises(AuthenticationError):
        decode_access_token(token)


def test_tampered_token_is_rejected():
    token = create_access_token(1)
    with pytest.raises(AuthenticationError):
        decode_access_token(token[:-3] + "abc")


def test_token_signed_with_another_key_is_rejected():
    forged = jwt.encode({"sub": "1"}, "some-other-secret-key-of-32-bytes-long!!", algorithm="HS256")
    with pytest.raises(AuthenticationError):
        decode_access_token(forged)


def test_token_without_subject_is_rejected():
    settings = get_settings()
    token = jwt.encode({"foo": "bar"}, settings.secret_key, algorithm=settings.jwt_algorithm)
    with pytest.raises(AuthenticationError):
        decode_access_token(token)


def test_token_with_non_numeric_subject_is_rejected():
    settings = get_settings()
    token = jwt.encode({"sub": "abc"}, settings.secret_key, algorithm=settings.jwt_algorithm)
    with pytest.raises(AuthenticationError):
        decode_access_token(token)
