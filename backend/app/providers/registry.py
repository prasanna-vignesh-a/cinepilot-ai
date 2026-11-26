"""
Provider Registry & Multi-Provider Dispatcher.
Orchestrates parallel queries across BookMyShow, District, and Simulator.
Isolates failures with circuit-breaker protection so partial results are safely preserved.
"""

import asyncio
from typing import List, Dict, Optional, Any
from app.providers.base import BaseBookingProvider
from app.providers.bookmyshow.adapter import BookMyShowAdapter
from app.providers.district.adapter import DistrictAdapter
from app.providers.simulator import SimulatorProviderAdapter
from app.models.domain import Movie, Showtime, SeatMap, BookingSession
from app.core.logging import get_logger

logger = get_logger("ProviderRegistry")


class ProviderRegistry:
    """Manages active booking providers and provides fault-tolerant parallel execution."""

    def __init__(self):
        self.providers: Dict[str, BaseBookingProvider] = {}
        self._initialize_providers()

    def _initialize_providers(self):
        from app.providers.simulator import SimulatorProviderAdapter

        bms = BookMyShowAdapter()
        district = DistrictAdapter()
        sim = SimulatorProviderAdapter()

        self.register_provider(bms)
        self.register_provider(district)
        self.register_provider(sim)

    def register_provider(self, provider: BaseBookingProvider):
        self.providers[provider.provider_id] = provider
        logger.info(f"Registered provider: {provider.name} ({provider.provider_id})")

    def get_provider(self, provider_id: str) -> Optional[BaseBookingProvider]:
        return self.providers.get(provider_id)

    async def search_movies_all(self, city: str, query: Optional[str] = None) -> List[Movie]:
        """Query all healthy providers in parallel and deduplicate results by movie title."""
        tasks = [
            p.search_movies(city, query)
            for p in self.providers.values()
            if p.is_healthy
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        merged: Dict[str, Movie] = {}
        for res in results:
            if isinstance(res, list):
                for m in res:
                    norm_title = m.title.strip().lower()
                    if norm_title not in merged:
                        merged[norm_title] = m
                    else:
                        # Merge available formats
                        existing_fmts = set(merged[norm_title].available_formats)
                        existing_fmts.update(m.available_formats)
                        merged[norm_title].available_formats = list(existing_fmts)
            elif isinstance(res, Exception):
                logger.warning(f"Provider movie search task raised exception: {res}")

        return list(merged.values())

    async def search_shows_all(
        self,
        city: str,
        movie_title: Optional[str] = None,
        date_str: Optional[str] = None,
        neighbourhood: Optional[str] = None
    ) -> List[Showtime]:
        """Query all healthy providers for showtimes concurrently."""
        tasks = [
            p.search_shows(city, movie_title, date_str, neighbourhood)
            for p in self.providers.values()
            if p.is_healthy
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        combined_shows: List[Showtime] = []
        for res in results:
            if isinstance(res, list):
                combined_shows.extend(res)
            elif isinstance(res, Exception):
                logger.warning(f"Provider show search task raised exception: {res}")

        # Sort by proximity, then start time, then price
        combined_shows.sort(key=lambda s: (s.theatre_distance_km, s.start_time, s.min_price))
        return combined_shows

    async def get_seat_map(self, show_id: str, provider_id: Optional[str] = None) -> Optional[SeatMap]:
        """Fetch seat map from the specified provider, or try registered providers."""
        if provider_id and provider_id in self.providers:
            return await self.providers[provider_id].get_seat_map(show_id)

        # Fallback to any provider that knows this show
        for p in self.providers.values():
            if p.is_healthy:
                seat_map = await p.get_seat_map(show_id)
                if seat_map:
                    return seat_map
        return None

    def get_provider_status(self) -> Dict[str, Any]:
        """Return operational health status and capabilities of all providers."""
        return {
            p_id: {
                "name": p.name,
                "is_healthy": p.is_healthy,
                "consecutive_failures": p.consecutive_failures,
                "capabilities": [c.value for c in p.capabilities]
            }
            for p_id, p in self.providers.items()
        }


# Singleton registry
provider_registry = ProviderRegistry()
