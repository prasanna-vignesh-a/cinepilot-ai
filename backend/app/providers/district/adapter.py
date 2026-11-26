"""
District Provider Adapter.
Integrates cinema showtime search, pricing comparison, and handoff.
"""

from typing import List, Dict, Optional, Set
from app.providers.base import BaseBookingProvider
from app.models.domain import (
    Movie, Showtime, SeatMap, BookingSession, ProviderCapability
)
from app.repositories.store import store
from app.core.logging import get_logger

logger = get_logger("DistrictAdapter")


class DistrictAdapter(BaseBookingProvider):
    """Adapter for District movie showtime and ticketing platform."""

    def __init__(self):
        super().__init__(
            provider_id="district",
            name="District",
            base_url="https://district.in"
        )

    @property
    def capabilities(self) -> Set[ProviderCapability]:
        return {
            ProviderCapability.SEARCH_MOVIES,
            ProviderCapability.SEARCH_SHOWS,
            ProviderCapability.GET_SEAT_MAP,
            ProviderCapability.CHECKOUT_HANDOFF
        }

    async def search_cities(self) -> List[str]:
        return ["Bangalore", "Mumbai", "Delhi-NCR", "Hyderabad"]

    async def search_movies(self, city: str, query: Optional[str] = None) -> List[Movie]:
        try:
            movies = store.get_movies(query=query)
            self.record_success()
            return movies
        except Exception as e:
            logger.error(f"District movie search error: {e}")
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
                if s.provider == "district"
            ]
            self.record_success()
            return shows
        except Exception as e:
            logger.error(f"District show search error: {e}")
            self.record_failure()
            return []

    async def get_show_details(self, show_id: str) -> Optional[Showtime]:
        show = store.shows.get(show_id)
        if show and show.provider == "district":
            return show
        return None

    async def get_seat_map(self, show_id: str) -> Optional[SeatMap]:
        try:
            seat_map = store.get_seat_map(show_id)
            self.record_success()
            return seat_map
        except Exception as e:
            logger.error(f"District seat map error: {e}")
            self.record_failure()
            return None

    async def initiate_booking(
        self,
        show_id: str,
        seats: List[str],
        user_info: Dict[str, str]
    ) -> BookingSession:
        session = store.create_booking_session(
            show_id=show_id,
            seats=seats,
            user_id=user_info.get("user_id", "user_default"),
            user_email=user_info.get("email", ""),
            user_phone=user_info.get("phone", "")
        )
        session.official_checkout_url = f"https://district.in/events/{show_id}/checkout?seats={','.join(seats)}"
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
