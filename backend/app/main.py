"""FastAPI application factory."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.exceptions import AppError, ConflictError, RateLimitError
from app.routers import auth, bookings, events
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if os.getenv("SEED_ON_START", "false").lower() == "true":
        with SessionLocal() as session:
            try:
                seed_database(
                    session,
                    admin_email=os.getenv("ADMIN_EMAIL", "admin@example.com").strip(),
                    admin_password=os.getenv("ADMIN_PASSWORD", "Admin@12345"),
                )
            except ConflictError:  # pragma: no cover - concurrent cold-start race
                pass
    yield


def _summarise(errors: list[dict]) -> str:
    """Turn pydantic errors into one readable sentence, e.g. 'tickets: Input should be ...'."""
    parts = []
    for error in errors:
        field = ".".join(str(part) for part in error["loc"][1:]) or "request"
        parts.append(f"{field}: {error['msg'].removeprefix('Value error, ')}")
    return "; ".join(parts)


def create_app() -> FastAPI:
    """Build the application (a factory keeps tests isolated)."""
    app = FastAPI(
        title="Event Ticket Booking API",
        version="1.0.0",
        description="Browse events, book tickets and manage events as an admin.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(get_settings().cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if request.url.path.startswith("/api/auth"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        headers = None
        if exc.status_code == 401:
            headers = {"WWW-Authenticate": "Bearer"}
        elif isinstance(exc, RateLimitError):
            headers = {"Retry-After": str(exc.retry_after)}
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Never echo the submitted values back (they may contain passwords).
        errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": _summarise(errors), "errors": errors})

    @app.get("/api/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth.router)
    app.include_router(events.router)
    app.include_router(bookings.router)
    return app


app = create_app()
