"""Domain errors.

Services raise these; a single handler in ``main`` converts them into JSON
responses of the form ``{"detail": "<clear message>"}``.
"""


class AppError(Exception):
    """Base class for all expected, user-facing errors."""

    status_code = 500

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class AuthenticationError(AppError):
    """Missing, invalid or expired credentials."""

    status_code = 401


class PermissionDeniedError(AppError):
    """Authenticated, but not allowed to perform the action."""

    status_code = 403


class NotFoundError(AppError):
    """The requested resource does not exist."""

    status_code = 404


class ConflictError(AppError):
    """The request clashes with existing data (e.g. duplicate event code)."""

    status_code = 409


class BusinessRuleError(AppError):
    """A valid request that breaks a business rule (sold out, event started...)."""

    status_code = 400


class InvalidInputError(AppError):
    """Semantically invalid input, e.g. an inverted date or price range."""

    status_code = 422


class RateLimitError(AppError):
    """Caller exceeded the allowed request rate."""

    status_code = 429

    def __init__(self, detail: str, retry_after: int = 60) -> None:
        super().__init__(detail)
        self.retry_after = retry_after
