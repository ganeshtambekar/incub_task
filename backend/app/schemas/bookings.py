"""Schemas for bookings."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Money
from app.schemas.events import EventOut


class BookRequest(BaseModel):
    """Whole number of tickets; strict so 1.5, "2" and true are rejected."""

    tickets: int = Field(strict=True, ge=1)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event: EventOut
    tickets: int
    total_price: Money
    booked_at: datetime
    status: str
    cancelled_at: datetime | None = None
