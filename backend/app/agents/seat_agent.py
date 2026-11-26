"""
Seat Intelligence Agent for CinePilot AI.
Interfaces with the mathematical seat engine to find and score contiguous seat blocks.
"""

import time
from app.agents.base import BaseAgent
from app.orchestration.state import CinePilotState
from app.seat_engine.engine import seat_engine
from app.repositories.store import store


class SeatIntelligenceAgent(BaseAgent):
    """Retrieves live seat maps and evaluates optimal contiguous seats according to user preferences."""

    def __init__(self):
        super().__init__(name="Seat Intelligence Agent")

    async def run_async(self, state: CinePilotState) -> CinePilotState:
        start_time = time.time()
        showtimes = state.get("showtimes", [])
        prefs = state.get("extracted_preferences", {})

        if not showtimes:
            self.record_trace(
                state=state,
                action="analyze_seats",
                status="skipped",
                start_time=start_time,
                details={"reason": "No showtimes available to inspect seats"}
            )
            return state

        # Focus on top show or specifically selected show
        target_show_id = state.get("selected_show_id") or showtimes[0]["id"]
        state["selected_show_id"] = target_show_id

        seat_map = store.get_seat_map(target_show_id)
        if not seat_map:
            self.record_trace(
                state=state,
                action="analyze_seats",
                status="error",
                start_time=start_time,
                details={"reason": f"Seat map unavailable for show {target_show_id}"}
            )
            return state

        party_size = prefs.get("party_size", 2)
        pos_pref = prefs.get("seat_position", "centre")
        max_b = prefs.get("max_budget_per_ticket")

        recommended_blocks = seat_engine.find_best_seats(
            seat_map=seat_map,
            required_seats=party_size,
            position_preference=pos_pref,
            max_budget_per_ticket=max_b,
            top_n=3
        )

        state["seat_map"] = seat_map.to_dict()
        state["seat_recommendations"] = [b.to_dict() for b in recommended_blocks]

        # Pre-select the top recommended seat block if none explicitly selected
        if recommended_blocks and not state.get("selected_seats"):
            state["selected_seats"] = recommended_blocks[0].seat_ids

        self.record_trace(
            state=state,
            action="analyze_seats",
            status="completed",
            start_time=start_time,
            details={
                "show_id": target_show_id,
                "party_size": party_size,
                "blocks_found": len(recommended_blocks),
                "top_block": recommended_blocks[0].to_dict() if recommended_blocks else None
            }
        )
        return state
