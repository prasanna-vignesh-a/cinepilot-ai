"""
Showtime Research Agent for CinePilot AI.
Queries supported booking providers and normalizes showtimes, formats, and pricing.
"""

import time
from app.agents.base import BaseAgent
from app.orchestration.state import CinePilotState
from app.providers.registry import provider_registry


class ShowtimeResearchAgent(BaseAgent):
    """Searches BookMyShow, District, and Simulator for matching shows and normalizes schema."""

    def __init__(self):
        super().__init__(name="Showtime Research Agent")

    async def run_async(self, state: CinePilotState) -> CinePilotState:
        start_time = time.time()
        prefs = state.get("extracted_preferences", {})
        city = prefs.get("city", "Bangalore")
        movie_title = prefs.get("movie_title")
        show_date = prefs.get("date")
        neighbourhood = prefs.get("neighbourhood")
        time_after = prefs.get("time_after")
        time_before = prefs.get("time_before")
        fmt = prefs.get("format")
        max_b = prefs.get("max_budget_per_ticket")

        shows = await provider_registry.search_shows_all(
            city=city,
            movie_title=movie_title,
            date_str=show_date,
            neighbourhood=neighbourhood
        )

        # Apply in-memory filters for time and format if specified
        if time_after:
            shows = [s for s in shows if s.start_time >= time_after]
        if time_before:
            shows = [s for s in shows if s.start_time <= time_before]
        if fmt:
            shows = [s for s in shows if fmt.lower() in s.screen_format.lower()]
        if max_b:
            shows = [s for s in shows if s.min_price <= max_b]

        show_dicts = [s.to_dict() for s in shows]
        state["showtimes"] = show_dicts

        self.record_trace(
            state=state,
            action="search_showtimes",
            status="completed",
            start_time=start_time,
            details={
                "city": city,
                "movie_title": movie_title,
                "date": show_date,
                "neighbourhood": neighbourhood,
                "count": len(show_dicts)
            }
        )
        return state
