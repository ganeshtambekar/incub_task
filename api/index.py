"""Vercel serverless entrypoint exposing the FastAPI ASGI application."""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402, F401

if os.getenv("VERCEL"):
    from app.database import SessionLocal, init_db
    from app.exceptions import ConflictError
    from app.seed import seed_database

    init_db()
    if os.getenv("SEED_ON_START", "false").lower() == "true":
        with SessionLocal() as session:
            try:
                seed_database(
                    session,
                    admin_email=os.getenv("ADMIN_EMAIL", "admin@example.com"),
                    admin_password=os.getenv("ADMIN_PASSWORD", "Admin@12345"),
                )
            except ConflictError:
                pass
