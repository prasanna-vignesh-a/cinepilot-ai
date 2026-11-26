"""
Booking Service for CinePilot AI.
Handles booking preparation, seat holding, confirmation, and release logic.
"""

from typing import List, Dict, Optional, Any
from app.repositories.store import store
from app.models.domain import BookingSession, BookingStatus


class BookingService:
    """Business logic service for ticket bookings."""

    @staticmethod
    def prepare_booking(
        show_id: str,
        seats: List[str],
        user_id: str = "user_default",
        user_email: str = "",
        user_phone: str = ""
    ) -> BookingSession:
        return store.create_booking_session(
            show_id=show_id,
            seats=seats,
            user_id=user_id,
            user_email=user_email,
            user_phone=user_phone
        )

    @staticmethod
    def confirm_booking(session_id: str, idempotency_key: Optional[str] = None) -> BookingSession:
        return store.confirm_booking(session_id=session_id, idempotency_key=idempotency_key)

    @staticmethod
    def get_booking(session_id: str) -> Optional[BookingSession]:
        return store.bookings.get(session_id)

    @staticmethod
    def cancel_booking(session_id: str) -> BookingSession:
        return store.cancel_or_expire_session(session_id=session_id, reason="user_cancelled")

    @staticmethod
    def list_user_bookings(user_id: str) -> List[BookingSession]:
        return [b for b in store.bookings.values() if b.user_id == user_id]


booking_service = BookingService()
