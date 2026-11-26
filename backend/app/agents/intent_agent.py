"""
Intent & Planning Agent for CinePilot AI.
Extracts structured preferences from natural language, detects missing information,
and formulates an execution plan for downstream agents.
"""

import re
import time
from typing import Dict, Any, List, Optional
from datetime import date, timedelta
from app.agents.base import BaseAgent
from app.orchestration.state import CinePilotState


class IntentAndPlanningAgent(BaseAgent):
    """Parses natural-language queries into typed booking constraints and plans workflow execution."""

    def __init__(self):
        super().__init__(name="Intent & Planning Agent")

    def run(self, state: CinePilotState) -> CinePilotState:
        start_time = time.time()
        user_msg = state.get("user_message", "").strip()
        existing_prefs = state.get("extracted_preferences", {})

        # Merge new extractions onto existing preferences (supporting conversational corrections)
        extracted = dict(existing_prefs)
        msg_lower = user_msg.lower()

        # 1. City extraction
        cities = ["bangalore", "bengaluru", "mumbai", "delhi", "hyderabad", "chennai", "pune"]
        for c in cities:
            if c in msg_lower:
                extracted["city"] = "Bangalore" if c in ("bangalore", "bengaluru") else c.title()
                break
        if "city" not in extracted:
            extracted["city"] = "Bangalore"  # Default

        # 2. Neighbourhood extraction
        neighbourhoods = [
            "brookefield", "whitefield", "koramangala", "indiranagar",
            "mahadevapura", "bellandur", "marathahalli", "jp nagar", "jayanagar"
        ]
        for nh in neighbourhoods:
            if nh in msg_lower:
                extracted["neighbourhood"] = nh.title()
                break

        # 3. Movie Title extraction
        known_titles = {
            "dune": "Dune: Part Two",
            "dune 2": "Dune: Part Two",
            "dune: part two": "Dune: Part Two",
            "interstellar": "Interstellar (Re-Release)",
            "kalki": "Kalki 2898 AD",
            "stree 2": "Stree 2: Sarkate Ka Aatank",
            "stree": "Stree 2: Sarkate Ka Aatank",
            "devara": "Devara: Part 1"
        }
        for kw, full_title in known_titles.items():
            if kw in msg_lower:
                extracted["movie_title"] = full_title
                break

        # 4. Date extraction
        today = date.today()
        if "today" in msg_lower:
            extracted["date"] = today.isoformat()
            extracted["date_label"] = "Today"
        elif "tomorrow" in msg_lower:
            extracted["date"] = (today + timedelta(days=1)).isoformat()
            extracted["date_label"] = "Tomorrow"
        elif "saturday" in msg_lower:
            days_to_sat = (5 - today.weekday()) % 7
            if days_to_sat == 0:
                days_to_sat = 7
            sat_date = today + timedelta(days=days_to_sat)
            extracted["date"] = sat_date.isoformat()
            extracted["date_label"] = f"Saturday ({sat_date.strftime('%b %d')})"
        elif "sunday" in msg_lower:
            days_to_sun = (6 - today.weekday()) % 7
            if days_to_sun == 0:
                days_to_sun = 7
            sun_date = today + timedelta(days=days_to_sun)
            extracted["date"] = sun_date.isoformat()
            extracted["date_label"] = f"Sunday ({sun_date.strftime('%b %d')})"

        # 5. Time extraction
        if "after 6 pm" in msg_lower or "after 6pm" in msg_lower or "after 18" in msg_lower:
            extracted["time_after"] = "18:00"
            extracted["time_preference"] = "After 6:00 PM"
        elif "after 7 pm" in msg_lower or "after 7pm" in msg_lower or "after 19" in msg_lower:
            extracted["time_after"] = "19:00"
            extracted["time_preference"] = "After 7:00 PM"
        elif "evening" in msg_lower:
            extracted["time_after"] = "17:30"
            extracted["time_preference"] = "Evening"
        elif "night" in msg_lower:
            extracted["time_after"] = "20:00"
            extracted["time_preference"] = "Night"
        elif "afternoon" in msg_lower:
            extracted["time_after"] = "12:00"
            extracted["time_before"] = "16:00"
            extracted["time_preference"] = "Afternoon"
        elif "morning" in msg_lower:
            extracted["time_before"] = "12:00"
            extracted["time_preference"] = "Morning"

        # 6. Party size / Tickets extraction
        party_size_match = re.search(r'(\d+)\s*(people|person|persons|tickets|seats|ticket|seat)', msg_lower)
        if party_size_match:
            extracted["party_size"] = int(party_size_match.group(1))
        elif "three people" in msg_lower or "three tickets" in msg_lower or "three seats" in msg_lower or "3 people" in msg_lower:
            extracted["party_size"] = 3
        elif "two people" in msg_lower or "two tickets" in msg_lower or "two seats" in msg_lower or "couple" in msg_lower or "pair" in msg_lower:
            extracted["party_size"] = 2
        elif "four people" in msg_lower or "four tickets" in msg_lower or "4 people" in msg_lower:
            extracted["party_size"] = 4
        elif "one person" in msg_lower or "solo" in msg_lower or "single ticket" in msg_lower:
            extracted["party_size"] = 1
        elif "party_size" not in extracted:
            extracted["party_size"] = 2  # standard default

        # 7. Budget extraction
        total_budget_match = re.search(r'(?:₹|rs\.?|inr)?\s*([\d,]+)\s*(?:in total|total|all total|max total)', msg_lower)
        if total_budget_match:
            val_str = total_budget_match.group(1).replace(",", "")
            extracted["total_budget"] = float(val_str)
            if extracted.get("party_size"):
                extracted["max_budget_per_ticket"] = round(extracted["total_budget"] / extracted["party_size"], 2)
        else:
            per_ticket_match = re.search(r'(?:under|below|max|budget)\s*(?:₹|rs\.?|inr)?\s*([\d,]+)', msg_lower)
            if per_ticket_match:
                val_str = per_ticket_match.group(1).replace(",", "")
                val = float(val_str)
                if val > 1000 and "total_budget" not in extracted:
                    extracted["total_budget"] = val
                    extracted["max_budget_per_ticket"] = round(val / extracted.get("party_size", 2), 2)
                else:
                    extracted["max_budget_per_ticket"] = val

        # 8. Seat position preference
        if "behind the middle" in msg_lower or "behind middle" in msg_lower or "slightly behind" in msg_lower:
            extracted["seat_position"] = "centre"
            extracted["seat_position_detail"] = "Centre, slightly behind the middle"
        elif "centre" in msg_lower or "center" in msg_lower or "middle" in msg_lower:
            extracted["seat_position"] = "centre"
            extracted["seat_position_detail"] = "Centre"
        elif "back" in msg_lower or "rear" in msg_lower or "last row" in msg_lower:
            extracted["seat_position"] = "back"
            extracted["seat_position_detail"] = "Back rows"
        elif "front" in msg_lower:
            extracted["seat_position"] = "front"
            extracted["seat_position_detail"] = "Front rows"
        else:
            extracted["seat_position"] = "centre"
            extracted["seat_position_detail"] = "Centre, slightly behind the middle (Default)"

        # 9. Format preference
        formats = ["imax", "4dx", "3d", "dolby atmos", "dolby"]
        for fmt in formats:
            if fmt in msg_lower:
                extracted["format"] = fmt.upper()
                break

        # 10. Approval / Booking Confirmation Intent
        confirm_phrases = ["confirm booking", "yes book", "proceed to book", "approve", "book it", "confirm", "yes please", "pay now", "proceed"]
        book_request_phrases = ["book these", "book seats", "book tickets", "book the selected", "book show", "book now"]

        if any(p in msg_lower for p in confirm_phrases):
            extracted["intent_action"] = "CONFIRM_BOOKING"
            state["user_approved"] = True
        elif any(p in msg_lower for p in book_request_phrases) or ("book" in msg_lower and any(s in msg_lower for s in ["seat", "ticket", "these", "selected"])):
            extracted["intent_action"] = "PREPARE_BOOKING"
        elif existing_prefs.get("intent_action") in ("CONFIRM_BOOKING", "PREPARE_BOOKING"):
            extracted["intent_action"] = existing_prefs["intent_action"]
        elif any(w in msg_lower for w in ["recommend", "find", "search", "show", "watch", "book", "tickets"]):
            extracted["intent_action"] = "DISCOVER_AND_RECOMMEND"
        else:
            extracted["intent_action"] = "CONVERSATIONAL"

        # Check for missing essential information
        missing: List[str] = []
        is_clarification = False

        # If user message was purely a greeting with no constraints
        if len(user_msg.split()) <= 2 and msg_lower in ("hi", "hello", "hey", "help", "good morning"):
            is_clarification = True
            missing = ["movie_title", "city", "date"]

        # Structured planning
        planned_steps = [
            "IntentAndPlanningAgent",
            "MovieDiscoveryAgent",
            "ShowtimeResearchAgent",
            "SeatIntelligenceAgent",
            "RecommendationAgent"
        ]
        if extracted.get("intent_action") == "CONFIRM_BOOKING":
            planned_steps.append("BookingAgent")

        state["extracted_preferences"] = extracted
        state["missing_fields"] = missing
        state["is_clarification_needed"] = is_clarification
        state["planned_steps"] = planned_steps

        self.record_trace(
            state=state,
            action="parse_intent",
            status="completed",
            start_time=start_time,
            details={"extracted": extracted, "missing": missing, "planned": planned_steps}
        )
        return state
