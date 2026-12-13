"""Booking endpoints. Every route requires a valid token."""
from fastapi import APIRouter, Depends, Query, status

from app.dependencies import get_booking_service, get_current_user
from app.models import Booking, User
from app.schemas.bookings import BookingOut, BookRequest
from app.services.booking_service import BookingService

router = APIRouter(tags=["bookings"], dependencies=[Depends(get_current_user)])


@router.post("/api/events/{event_id}/book", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def book_tickets(
    event_id: int,
    data: BookRequest,
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> Booking:
    """Book ``tickets`` tickets, e.g. ``{"tickets": 2}``; seats available decrease accordingly."""
    return service.book(current_user, event_id, data.tickets)


@router.get("/api/bookings/me", response_model=list[BookingOut])
def my_bookings(
    limit: int = Query(100, ge=1, le=500, description="Maximum bookings to return"),
    offset: int = Query(0, ge=0, description="Number of bookings to skip"),
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> list[Booking]:
    """The logged-in user's bookings, newest first."""
    return service.list_for_user(current_user, limit=limit, offset=offset)


@router.post("/api/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
) -> Booking:
    """Cancel one of your own bookings before the event starts; its tickets return to the event."""
    return service.cancel(current_user, booking_id)
