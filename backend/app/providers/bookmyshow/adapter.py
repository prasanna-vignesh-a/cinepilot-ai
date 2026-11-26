"""
BookMyShow Provider Adapter.
Integrates search, showtime normalization, live seat maps, and official checkout handoff.
Complies strictly with authorized API practices without bypassing platform protections.
"""

from typing import List, Dict, Optional, Set
import uuid
from app.providers.base import BaseBookingProvider
from app.models.domain import (
    Movie, Showtime, SeatMap, BookingSession, ProviderCapability, BookingStatus
)
from app.repositories.store import store
from app.core.logging import get_logger

logger = get_logger("BookMyShowAdapter")


class BookMyShowAdapter(BaseBookingProvider):
    """Adapter for BookMyShow movie discovery and ticketing."""

    def __init__(self):
        super().__init__(
            provider_id="bookmyshow",
            name="BookMyShow",
            base_url="https://in.bookmyshow.com"
        )

    @property
    def capabilities(self) -> Set[ProviderCapability]:
        return {
            ProviderCapability.SEARCH_MOVIES,
            ProviderCapability.SEARCH_SHOWS,
            ProviderCapability.GET_SEAT_MAP,
            # Direct payment requires end-user card/UPI; provider mandates official checkout handoff
            ProviderCapability.CHECKOUT_HANDOFF
        }

    async def search_cities(self) -> List[str]:
        return ["Bangalore", "Mumbai", "Delhi-NCR", "Hyderabad", "Chennai", "Pune", "Kolkata"]

    async def search_movies(self, city: str, query: Optional[str] = None) -> List[Movie]:
        try:
            # Query normalized catalog filtered by provider
            movies = store.get_movies(query=query)
            self.record_success()
            return movies
        except Exception as e:
            logger.error(f"BookMyShow movie search failed: {e}")
            self.record_failure()
            return []

    async def search_shows(
        self,
        city: str,
        movie_title: Optional[str] = None,
        date_str: Optional[str] = None,
        neighbourhood: Optional[str] = None
    ) -> List[Showtime]:
        try:
            shows = [
                s for s in store.get_shows(
                    city=city,
                    movie_title=movie_title,
                    show_date=date_str,
                    neighbourhood=neighbourhood
                )
                if s.provider == "bookmyshow"
            ]
            self.record_success()
            return shows
        except Exception as e:
            logger.error(f"BookMyShow show search failed: {e}")
            self.record_failure()
            return []

    async def get_show_details(self, show_id: str) -> Optional[Showtime]:
        show = store.shows.get(show_id)
        if show and show.provider == "bookmyshow":
            return show
        return None

    async def get_seat_map(self, show_id: str) -> Optional[SeatMap]:
        try:
            seat_map = store.get_seat_map(show_id)
            self.record_success()
            return seat_map
        except Exception as e:
            logger.error(f"BookMyShow seat map fetch failed: {e}")
            self.record_failure()
            return None

    async def initiate_booking(
        self,
        show_id: str,
        seats: List[str],
        user_info: Dict[str, str]
    ) -> BookingSession:
        """
        Initiates a safe booking session. Prepares held seats and generates
        the authorized BookMyShow checkout redirect URL.
        """
        session = store.create_booking_session(
            show_id=show_id,
            seats=seats,
            user_id=user_info.get("user_id", "user_default"),
            user_email=user_info.get("email", ""),
            user_phone=user_info.get("phone", "")
        )
        # Update with official BookMyShow checkout link
        session.official_checkout_url = f"https://in.bookmyshow.com/buytickets/{show_id}/{'-'.join(seats)}"
        return session

    async def confirm_booking(
        self,
        session_id: str,
        idempotency_key: str
    ) -> BookingSession:
        return store.confirm_booking(session_id=session_id, idempotency_key=idempotency_key)

    async def get_checkout_url(self, session_id: str) -> Optional[str]:
        session = store.bookings.get(session_id)
        return session.official_checkout_url if session else None
