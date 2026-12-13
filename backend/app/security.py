"""Password hashing (bcrypt) and JWT access tokens (PyJWT)."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import bcrypt
import jwt

from app.clock import utcnow
from app.config import get_settings
from app.exceptions import AuthenticationError


def hash_password(plain_password: str) -> str:
    """Return a salted bcrypt hash of ``plain_password``."""
    salt = bcrypt.gensalt(rounds=get_settings().bcrypt_rounds)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a password against its hash; malformed hashes simply fail."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    user_id: int,
    expires_delta: timedelta | None = None,
    now: datetime | None = None,
    token_version: int = 1,
) -> str:
    """Create a signed JWT whose ``sub`` claim is the user id."""
    settings = get_settings()
    issued_at = now or utcnow()
    lifetime = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    claims = {
        "sub": str(user_id),
        "jti": uuid4().hex,
        "ver": token_version,
        "iat": issued_at,
        "exp": issued_at + lifetime,
    }
    return jwt.encode(claims, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token_claims(token: str) -> dict:
    """Validate ``token`` and return normalized subject, ``jti``, ``ver`` and ``exp``."""
    settings = get_settings()
    try:
        claims = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        user_id = int(claims["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AuthenticationError("Invalid or expired token") from exc
    exp_raw = claims.get("exp")
    exp_dt = datetime.fromtimestamp(exp_raw, tz=timezone.utc) if isinstance(exp_raw, (int, float)) else None
    ver_raw = claims.get("ver")
    return {
        "sub": user_id,
        "jti": claims.get("jti"),
        "ver": int(ver_raw) if ver_raw is not None else None,
        "exp": exp_dt,
    }


def decode_access_token(token: str) -> int:
    """Validate ``token`` and return the user id it was issued for."""
    return int(decode_access_token_claims(token)["sub"])
