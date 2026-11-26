"""
Base Booking Provider Interface.
Defines standard provider capabilities and abstract methods for provider adapters.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any, Set
from app.models.domain import (
    Movie, Theatre, Showtime, SeatMap, BookingSession,
    ProviderCapability, SeatStatus
)


class BaseBookingProvider(ABC):
    """Abstract Base Class for Movie Booking Providers."""

    def __init__(self, provider_id: str, name: str, base_url: str):
        self.provider_id = provider_id
        self.name = name
        self.base_url = base_url
        self.is_healthy: bool = True
        self.consecutive_failures: int = 0
        self.max_failures_before_tripping: int = 3

    @property
    @abstractmethod
    def capabilities(self) -> Set[ProviderCapability]:
        """Set of supported capabilities for this provider."""
        pass

    def supports(self, capability: ProviderCapability) -> bool:
        """Check if provider supports a specific capability."""
        return capability in self.capabilities

    @abstractmethod
    async def search_cities(self) -> List[str]:
        """Retrieve list of supported cities."""
        pass

    @abstractmethod
    async def search_movies(self, city: str, query: Optional[str] = None) -> List[Movie]:
        """Search available movies in a city."""
        pass

    @abstractmethod
    async def search_shows(
        self,
        city: str,
        movie_title: Optional[str] = None,
        date_str: Optional[str] = None,
        neighbourhood: Optional[str] = None
    ) -> List[Showtime]:
        """Search matching showtimes across theatres."""
        pass

    @abstractmethod
    async def get_show_details(self, show_id: str) -> Optional[Showtime]:
        """Get verified details for a specific show."""
        pass

    @abstractmethod
    async def get_seat_map(self, show_id: str) -> Optional[SeatMap]:
        """Retrieve live seat layout and availability for a show."""
        pass

    @abstractmethod
    async def initiate_booking(
        self,
        show_id: str,
        seats: List[str],
        user_info: Dict[str, str]
    ) -> BookingSession:
        """Initiate seat hold and booking session."""
        pass

    @abstractmethod
    async def confirm_booking(
        self,
        session_id: str,
        idempotency_key: str
    ) -> BookingSession:
        """Confirm booking and issue verified ticket reference."""
        pass

    @abstractmethod
    async def get_checkout_url(self, session_id: str) -> Optional[str]:
        """Get official provider handoff checkout URL."""
        pass

    def record_success(self):
        """Reset failure counter on successful request."""
        self.consecutive_failures = 0
        self.is_healthy = True

    def record_failure(self):
        """Increment failure counter and trip circuit breaker if threshold reached."""
        self.consecutive_failures += 1
        if self.consecutive_failures >= self.max_failures_before_tripping:
            self.is_healthy = False
