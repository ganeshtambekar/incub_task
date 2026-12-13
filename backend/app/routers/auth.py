"""/api/auth endpoints."""
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import enforce_auth_ip_rate_limit, get_auth_service, get_current_user, get_token_claims
from app.models import User
from app.rate_limit import enforce_rate_limit
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_auth_ip_rate_limit)],
)
def register(data: RegisterRequest, service: AuthService = Depends(get_auth_service)) -> User:
    """Create a regular user account."""
    return service.register(data)


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(enforce_auth_ip_rate_limit)])
def login(
    data: LoginRequest,
    db: Session = Depends(get_db),
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Exchange credentials for a JWT access token."""
    enforce_rate_limit(
        db,
        f"login:email:{data.email.strip().lower()}",
        limit=get_settings().rate_limit_login_account_per_min,
    )
    user, token = service.login(data.email, data.password)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> User:
    """Return the authenticated user (used by the SPA to restore a session)."""
    return current_user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    claims: dict = Depends(get_token_claims),
    _: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    """Revoke the current JWT immediately so it cannot be replayed."""
    service.revoke_token(claims["jti"], claims["exp"])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
def logout_all(
    current_user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    """Invalidate every active JWT issued for this account."""
    service.revoke_all_sessions(current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
