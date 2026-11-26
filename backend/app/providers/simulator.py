"""
High-Fidelity Sandbox / Simulator Provider Adapter.
Provides deterministic, testable provider behaviors with full seat maps and booking flows.
"""

from typing import List, Dict, Optional, Set
from app.providers.base import BaseBookingProvider
from app.models.domain import (
    Movie, Showtime, SeatMap, BookingSession, ProviderCapability
)
from app.repositories.store import store


class SimulatorProviderAdapter(BaseBookingProvider):
    """Simulator provider delivering offline high-fidelity movie discovery and booking."""

    def __init__(self, provider_id: str = "simulator", name: str = "CinePilot Simulator"):
        super().__init__(provider_id=provider_id, name=name, base_url="https://simulator.cinepilot.internal")

    @property
    def capabilities(self) -> Set[ProviderCapability]:
        return {
            ProviderCapability.SEARCH_MOVIES,
            ProviderCapability.SEARCH_SHOWS,
            ProviderCapability.GET_SEAT_MAP,
            ProviderCapability.DIRECT_BOOKING,
            ProviderCapability.CHECKOUT_HANDOFF,
            ProviderCapability.CANCEL_BOOKING
        }

    async def search_cities(self) -> List[str]:
        return ["Bangalore", "Mumbai", "Delhi-NCR", "Hyderabad", "Chennai"]

    async def search_movies(self, city: str, query: Optional[str] = None) -> List[Movie]:
        return store.get_movies(query=query)

    async def search_shows(
        self,
        city: str,
        movie_title: Optional[str] = None,
        date_str: Optional[str] = None,
        neighbourhood: Optional[str] = None
    ) -> List[Showtime]:
        return store.get_shows(
            city=city,
            movie_title=movie_title,
            show_date=date_str,
            neighbourhood=neighbourhood
        )

    async def get_show_details(self, show_id: str) -> Optional[Showtime]:
        return store.shows.get(show_id)

    async def get_seat_map(self, show_id: str) -> Optional[SeatMap]:
        return store.get_seat_map(show_id)

    async def initiate_booking(
        self,
        show_id: str,
        seats: List[str],
        user_info: Dict[str, str]
    ) -> BookingSession:
        return store.create_booking_session(
            show_id=show_id,
            seats=seats,
            user_id=user_info.get("user_id", "user_default"),
            user_email=user_info.get("email", ""),
            user_phone=user_info.get("phone", "")
        )

    async def confirm_booking(
        self,
        session_id: str,
        idempotency_key: str
    ) -> BookingSession:
        return store.confirm_booking(session_id=session_id, idempotency_key=idempotency_key)

    async def get_checkout_url(self, session_id: str) -> Optional[str]:
        session = store.bookings.get(session_id)
        if session:
            return session.official_checkout_url
        return None
