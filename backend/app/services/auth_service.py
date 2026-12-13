"""Registration and authentication use-cases."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import AuthenticationError, ConflictError
from app.models import Role, User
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
        return user, create_access_token(user.id)

    def _find_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))
