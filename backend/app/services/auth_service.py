"""Registration and authentication use-cases."""
from datetime import datetime, timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clock import utcnow
from app.config import get_settings
from app.exceptions import AuthenticationError, ConflictError
from app.models import RevokedToken, Role, User
from app.schemas.auth import RegisterRequest
from app.security import create_access_token, hash_password, verify_password


class AuthService:
    """Creates accounts and verifies credentials."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def register(self, data: RegisterRequest, role: Role = Role.USER) -> User:
        """Create an account; emails are unique (case-insensitive)."""
        if self._find_by_email(data.email) is not None:
            raise ConflictError("An account with this email already exists")
        user = User(
            email=data.email,
            full_name=data.full_name,
            hashed_password=hash_password(data.password),
            role=role.value,
        )
        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError as exc:  # lost a race against a concurrent registration
            self.db.rollback()
            raise ConflictError("An account with this email already exists") from exc
        return user

    def login(self, email: str, password: str) -> tuple[User, str]:
        """Return the user and a fresh access token, or raise AuthenticationError."""
        user = self._find_by_email(email.strip().lower())
        if user is None or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        expires = (
            timedelta(minutes=get_settings().admin_token_expire_minutes) if user.role == Role.ADMIN else None
        )
        return user, create_access_token(user.id, expires_delta=expires, token_version=user.token_version)

    def revoke_token(self, jti: str | None, expires_at: datetime | None) -> None:
        """Blacklist one JWT by its ``jti`` until its expiry."""
        now = utcnow()
        self.db.execute(delete(RevokedToken).where(RevokedToken.expires_at < now))
        if jti and self.db.get(RevokedToken, jti) is None:
            self.db.add(RevokedToken(jti=jti, expires_at=expires_at or (now + timedelta(hours=1))))
        self.db.commit()

    def revoke_all_sessions(self, user: User) -> None:
        """Increment ``token_version`` so every previously issued JWT for ``user`` is invalid."""
        self.db.execute(
            update(User).where(User.id == user.id).values(token_version=User.token_version + 1),
            execution_options={"synchronize_session": False},
        )
        self.db.commit()
        self.db.refresh(user)

    def _find_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))
