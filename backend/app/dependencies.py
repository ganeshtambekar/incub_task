"""FastAPI dependencies: service providers and authentication."""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.exceptions import AuthenticationError, PermissionDeniedError
from app.models import Role, User
from app.security import decode_access_token
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from app.services.event_service import EventService

# auto_error=False so we can answer 401 (not FastAPI's default 403) ourselves.
bearer_scheme = HTTPBearer(auto_error=False, description="Paste the access token returned by /api/auth/login")


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the bearer token to a user or raise 401."""
    if credentials is None:
        raise AuthenticationError("Not authenticated")
    user = db.get(User, decode_access_token(credentials.credentials))
    if user is None:
        raise AuthenticationError("The account for this token no longer exists")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    """Allow only administrators."""
    if user.role != Role.ADMIN:
        raise PermissionDeniedError("Administrator access required")
    return user


def get_event_service(db: Session = Depends(get_db)) -> EventService:
    return EventService(db)


def get_booking_service(db: Session = Depends(get_db)) -> BookingService:
    return BookingService(db)
