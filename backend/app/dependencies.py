"""FastAPI dependencies: service providers and authentication."""
import ipaddress

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.exceptions import AuthenticationError, PermissionDeniedError
from app.models import RevokedToken, Role, User
from app.rate_limit import enforce_rate_limit
from app.security import decode_access_token_claims
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from app.services.event_service import EventService

# auto_error=False so we can answer 401 (not FastAPI's default 403) ourselves.
bearer_scheme = HTTPBearer(auto_error=False, description="Paste the access token returned by /api/auth/login")


def get_client_ip(request: Request) -> str:
    """Resolve client IP, preferring the leftmost X-Forwarded-For hop when proxied."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        first_hop = forwarded.split(",", 1)[0].strip()
        if first_hop:
            return first_hop
    return request.client.host if request.client else "unknown"


def _ip_in_allowlist(client_ip: str, allowlist: tuple[str, ...]) -> bool:
    try:
        addr = ipaddress.ip_address(client_ip)
    except ValueError:
        return False
    for entry in allowlist:
        try:
            if "/" in entry:
                if addr in ipaddress.ip_network(entry, strict=False):
                    return True
            elif addr == ipaddress.ip_address(entry):
                return True
        except ValueError:
            continue
    return False


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def get_token_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """Decode and validate the bearer JWT into claims."""
    if credentials is None:
        raise AuthenticationError("Not authenticated")
    return decode_access_token_claims(credentials.credentials)


def enforce_auth_ip_rate_limit(request: Request, db: Session = Depends(get_db)) -> None:
    """Protect login/register endpoints from high-volume brute force or spam by IP."""
    settings = get_settings()
    enforce_rate_limit(db, f"auth:ip:{get_client_ip(request)}", limit=settings.rate_limit_auth_per_min)


def get_current_user(
    request: Request,
    claims: dict = Depends(get_token_claims),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the bearer token to an active, non-revoked user and enforce rate limits."""
    settings = get_settings()
    enforce_rate_limit(db, f"api:ip:{get_client_ip(request)}", limit=settings.rate_limit_ip_per_min)
    user = db.get(User, claims["sub"])
    if user is None:
        raise AuthenticationError("The account for this token no longer exists")
    if claims["ver"] is not None and claims["ver"] != user.token_version:
        raise AuthenticationError("Session has been revoked. Please log in again")
    if claims["jti"] and db.get(RevokedToken, claims["jti"]) is not None:
        raise AuthenticationError("Token has been revoked. Please log in again")
    enforce_rate_limit(db, f"api:user:{user.id}", limit=settings.rate_limit_user_per_min)
    return user


def require_admin(request: Request, user: User = Depends(get_current_user)) -> User:
    """Allow only administrators (and enforce ADMIN_IP_ALLOWLIST when configured)."""
    if user.role != Role.ADMIN:
        raise PermissionDeniedError("Administrator access required")
    allowlist = get_settings().admin_ip_allowlist
    if allowlist and not _ip_in_allowlist(get_client_ip(request), allowlist):
        raise PermissionDeniedError("Administrator access is restricted from this network")
    return user


def get_event_service(db: Session = Depends(get_db)) -> EventService:
    return EventService(db)


def get_booking_service(db: Session = Depends(get_db)) -> BookingService:
    return BookingService(db)
