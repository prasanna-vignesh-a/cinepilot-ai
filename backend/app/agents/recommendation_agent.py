"""
Recommendation Agent for CinePilot AI.
Synthesizes multi-criteria rankings, balances trade-offs, and drafts transparent concierge responses.
"""

import time
from app.agents.base import BaseAgent
from app.orchestration.state import CinePilotState
from app.recommendations.engine import recommendation_engine
from app.models.domain import Showtime


class RecommendationAgent(BaseAgent):
    """Produces multi-strategy show and seat recommendations with transparent rationale."""

    def __init__(self):
        super().__init__(name="Recommendation Agent")

    async def run_async(self, state: CinePilotState) -> CinePilotState:
        start_time = time.time()
        showtimes_raw = state.get("showtimes", [])
        prefs = state.get("extracted_preferences", {})

        if not showtimes_raw:
            state["final_reply"] = (
                f"I searched for movies matching your request in {prefs.get('city', 'Bangalore')}, "
                f"but didn't find active shows matching all your constraints. "
                f"Would you like me to broaden the search to nearby theatres or adjust the showtime?"
            )
            self.record_trace(
                state=state,
                action="generate_recommendations",
                status="completed",
                start_time=start_time,
                details={"result": "No shows found"}
            )
            return state

        # Convert showtime dicts back to domain objects for evaluation
        shows = [
            Showtime(
                id=s["id"],
                provider=s["provider"],
                provider_show_id=s["provider_show_id"],
                movie_id=s["movie_id"],
                movie_title=s["movie_title"],
                theatre_id=s["theatre_id"],
                theatre_name=s["theatre_name"],
                screen_name=s["screen_name"],
                screen_format=s["screen_format"],
                language=s["language"],
                show_date=s["show_date"],
                start_time=s["start_time"],
                end_time=s["end_time"],
                min_price=s["min_price"],
                max_price=s["max_price"],
                availability_status=s["availability_status"],
                theatre_distance_km=s.get("theatre_distance_km", 0.0),
                theatre_rating=s.get("theatre_rating", 4.5),
                checkout_url=s.get("checkout_url")
            )
            for s in showtimes_raw
        ]

        party_size = prefs.get("party_size", 2)
        pos_pref = prefs.get("seat_position", "centre")
        max_b = prefs.get("max_budget_per_ticket")

        recs = recommendation_engine.generate_recommendations(
            shows=shows,
            required_seats=party_size,
            seat_position_preference=pos_pref,
            max_budget_per_ticket=max_b,
            top_k=4
        )

        state["recommendations"] = [r.to_dict() for r in recs]

        # Generate human-friendly concierge synthesis
        top_rec = recs[0] if recs else None
        if top_rec:
            seat_text = ""
            if top_rec.best_seat_block:
                sb = top_rec.best_seat_block
                seat_text = f" I've selected {len(sb.seats)} contiguous seats in **Row {sb.row} ({', '.join(sb.seats)})** which offers optimal center viewing."

            state["final_reply"] = (
                f"I found the ideal option for your request: **{top_rec.show.movie_title}** at "
                f"**{top_rec.show.theatre_name}** ({top_rec.show.screen_format}) at **{top_rec.show.start_time}** on {top_rec.show.show_date}.{seat_text}\n\n"
                f"• **Strategy:** {top_rec.strategy.value.replace('_', ' ').title()}\n"
                f"• **Estimated Total:** ₹{top_rec.total_cost:0.0f} for {party_size} tickets\n"
                f"• **Why this show:** {top_rec.explanation}\n\n"
                f"Review the seat map and show comparison below. When you're ready, say **'Confirm booking'** or click the button to proceed safely."
            )

        self.record_trace(
            state=state,
            action="generate_recommendations",
            status="completed",
            start_time=start_time,
            details={"rec_count": len(recs), "top_strategy": top_rec.strategy.value if top_rec else None}
        )
        return state
