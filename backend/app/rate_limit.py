"""Database-backed fixed-window rate limiter safe across serverless instances."""
from datetime import timedelta

from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clock import utcnow
from app.config import get_settings
from app.exceptions import RateLimitError
from app.models import RateLimitBucket


def enforce_rate_limit(db: Session, key: str, limit: int, window_seconds: int = 60, clock=utcnow) -> None:
    """Increment ``key`` inside the current window or raise ``RateLimitError`` (429)."""
    if not get_settings().rate_limit_enabled or limit <= 0:
        return

    now = clock()
    next_reset = now + timedelta(seconds=window_seconds)

    for _ in range(3):
        reset_rows = db.execute(
            update(RateLimitBucket)
            .where(RateLimitBucket.key == key, RateLimitBucket.window_reset_at <= now)
            .values(count=1, window_reset_at=next_reset),
            execution_options={"synchronize_session": False},
        ).rowcount
        if reset_rows:
            db.commit()
            return

        inc_rows = db.execute(
            update(RateLimitBucket)
            .where(
                RateLimitBucket.key == key,
                RateLimitBucket.window_reset_at > now,
                RateLimitBucket.count < limit,
            )
            .values(count=RateLimitBucket.count + 1),
            execution_options={"synchronize_session": False},
        ).rowcount
        if inc_rows:
            db.commit()
            return

        existing = db.get(RateLimitBucket, key)
        if existing is not None:
            if existing.window_reset_at <= now:
                continue  # expired right between our checks; retry reset
            retry_after = max(1, int((existing.window_reset_at - now).total_seconds()))
            raise RateLimitError(
                f"Too many requests. Please try again in {retry_after}s.",
                retry_after=retry_after,
            )

        # Lazily prune old expired buckets when creating a new bucket.
        db.execute(delete(RateLimitBucket).where(RateLimitBucket.window_reset_at <= now))
        db.add(RateLimitBucket(key=key, count=1, window_reset_at=next_reset))
        try:
            db.commit()
            return
        except IntegrityError:  # pragma: no cover - concurrent first-request insert race
            db.rollback()
