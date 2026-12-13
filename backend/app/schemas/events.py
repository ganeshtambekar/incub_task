"""Schemas for events."""
from datetime import datetime, timezone
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.schemas.common import Money


class EventCategory(StrEnum):
    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"
    OTHER = "other"


EventCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$"),
]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


def _assume_utc(value: datetime | None) -> datetime | None:
    """Naive datetimes are interpreted as UTC so comparisons are always aware."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class EventCreate(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    code: EventCode
    name: Title
    venue: Title
    category: EventCategory
    starts_at: datetime
    ticket_price: Money
    seats_available: int = Field(ge=0)

    _utc = field_validator("starts_at")(_assume_utc)


class EventUpdate(BaseModel):
    """Partial update. Seats are deliberately absent: use booking / add-seats."""

    model_config = ConfigDict(use_enum_values=True)

    code: EventCode | None = None
    name: Title | None = None
    venue: Title | None = None
    category: EventCategory | None = None
    starts_at: datetime | None = None
    ticket_price: Money | None = None

    _utc = field_validator("starts_at")(_assume_utc)

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "EventUpdate":
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price: Money
    seats_available: int


class AddSeatsRequest(BaseModel):
    """Whole number of extra seats; strict so 2.5, "10" and true are rejected."""

    seats: int = Field(strict=True, ge=1, le=100_000)
