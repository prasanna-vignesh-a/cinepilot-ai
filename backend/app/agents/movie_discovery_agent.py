"""
Movie Discovery Agent for CinePilot AI.
Searches available movies in the requested city and enriches movie metadata.
"""

import time
from app.agents.base import BaseAgent
from app.orchestration.state import CinePilotState
from app.providers.registry import provider_registry


class MovieDiscoveryAgent(BaseAgent):
    """Discovers movies playing in the target city and handles spelling variations and formats."""

    def __init__(self):
        super().__init__(name="Movie Discovery Agent")

    async def run_async(self, state: CinePilotState) -> CinePilotState:
        start_time = time.time()
        prefs = state.get("extracted_preferences", {})
        city = prefs.get("city", "Bangalore")
        query = prefs.get("movie_title")

        movies = await provider_registry.search_movies_all(city=city, query=query)
        movie_dicts = [m.to_dict() for m in movies]
        state["movies"] = movie_dicts

        self.record_trace(
            state=state,
            action="discover_movies",
            status="completed",
            start_time=start_time,
            details={"city": city, "query": query, "found_count": len(movie_dicts)}
        )
        return state
