"""/api/events endpoints. Every route requires a valid token; writes require an admin."""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Response, status

from app.dependencies import get_current_user, get_event_service, require_admin
from app.models import Event
from app.schemas.events import AddSeatsRequest, EventCategory, EventCreate, EventOut, EventUpdate
from app.services.event_service import EventFilters, EventService

router = APIRouter(prefix="/api/events", tags=["events"], dependencies=[Depends(get_current_user)])


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_event(data: EventCreate, service: EventService = Depends(get_event_service)) -> Event:
    """Add a new event (admin only)."""
    return service.create(data)


@router.get("", response_model=list[EventOut])
def list_events(
    limit: int = Query(100, ge=1, le=500, description="Maximum events to return"),
    offset: int = Query(0, ge=0, description="Number of events to skip"),
    service: EventService = Depends(get_event_service),
) -> list[Event]:
    """List upcoming events, soonest first."""
    return service.list_upcoming(limit=limit, offset=offset)


@router.get("/search", response_model=list[EventOut])
def search_events(
    q: str | None = Query(None, max_length=200, description="Free text matched against name, venue and code"),
    name: str | None = Query(None, max_length=200),
    venue: str | None = Query(None, max_length=200),
    category: EventCategory | None = None,
    date_from: date | None = Query(None, description="Events on or after this day (UTC)"),
    date_to: date | None = Query(None, description="Events on or before this day (UTC)"),
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
    include_past: bool = False,
    limit: int = Query(100, ge=1, le=500, description="Maximum events to return"),
    offset: int = Query(0, ge=0, description="Number of events to skip"),
    service: EventService = Depends(get_event_service),
) -> list[Event]:
    """Search events by name, venue, category, date range and/or price range.

    Only upcoming events are returned unless ``include_past`` is true.
    """
    filters = EventFilters(
        q=q,
        name=name,
        venue=venue,
        category=category.value if category else None,
        date_from=date_from,
        date_to=date_to,
        min_price=min_price,
        max_price=max_price,
        include_past=include_past,
    )
    return service.search(filters, limit=limit, offset=offset)


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: int, service: EventService = Depends(get_event_service)) -> Event:
    return service.get(event_id)


@router.put("/{event_id}", response_model=EventOut, dependencies=[Depends(require_admin)])
def update_event(event_id: int, data: EventUpdate, service: EventService = Depends(get_event_service)) -> Event:
    """Update event details; only the supplied fields change (admin only)."""
    return service.update(event_id, data)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_event(event_id: int, service: EventService = Depends(get_event_service)) -> Response:
    """Delete an event and its bookings (admin only)."""
    service.delete(event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/add-seats", response_model=EventOut, dependencies=[Depends(require_admin)])
def add_seats(event_id: int, data: AddSeatsRequest, service: EventService = Depends(get_event_service)) -> Event:
    """Add seats to an event, e.g. ``{"seats": 50}`` (admin only)."""
    return service.add_seats(event_id, data.seats)
