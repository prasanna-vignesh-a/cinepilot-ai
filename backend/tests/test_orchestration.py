"""
Unit Tests for End-to-End LangGraph Multi-Agent Orchestration.
"""

import unittest
import sys
import os
import asyncio

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.orchestration.graph import cinepilot_graph
from app.orchestration.state import CinePilotState
from app.models.domain import BookingStatus


class TestOrchestration(unittest.TestCase):

    def test_full_concierge_workflow(self):
        """
        Tests complete agentic execution on benchmark request:
        Natural language -> Intent -> Movie & Show Research -> Seat Intelligence -> Recommendation.
        """
        initial_state: CinePilotState = {
            "conversation_id": "test_e2e_conv",
            "user_id": "user_e2e",
            "user_message": (
                "I want to watch a movie in Bangalore this Saturday evening. "
                "Find a theatre near Brookefield, preferably after 6 PM. "
                "We are three people. Our budget is ₹1,000 in total. "
                "I prefer centre seats, slightly behind the middle."
            ),
            "messages": [],
            "extracted_preferences": {"city": "Bangalore"},
            "agent_traces": []
        }

        final_state = asyncio.run(cinepilot_graph.execute(initial_state))

        # 1. Intent verification
        prefs = final_state["extracted_preferences"]
        self.assertEqual(prefs.get("city"), "Bangalore")
        self.assertEqual(prefs.get("neighbourhood"), "Brookefield")
        self.assertEqual(prefs.get("party_size"), 3)

        # 2. Results verification
        self.assertTrue(len(final_state.get("showtimes", [])) > 0)
        self.assertIsNotNone(final_state.get("seat_map"))
        self.assertTrue(len(final_state.get("seat_recommendations", [])) > 0)
        self.assertTrue(len(final_state.get("recommendations", [])) > 0)
        self.assertTrue(len(final_state.get("agent_traces", [])) >= 4)
        self.assertIn("Dune: Part Two", final_state["final_reply"])

    def test_approval_barrier_enforcement(self):
        """
        Verifies that when a booking is requested, the system stops with
        `requires_approval=True` and does not confirm without explicit approval.
        """
        # Step 1: Trigger booking request without approval
        state_step1: CinePilotState = {
            "conversation_id": "test_approval_conv",
            "user_id": "user_test",
            "user_message": "Please book tickets for Dune 2 with seats E8 and E9",
            "messages": [],
            "extracted_preferences": {
                "city": "Bangalore",
                "movie_title": "Dune: Part Two",
                "party_size": 2,
                "intent_action": "PREPARE_BOOKING"  # triggers booking agent
            },
            "selected_show_id": "show_1",
            "selected_seats": ["E8", "E9"],
            "user_approved": False,  # Not yet explicitly approved!
            "agent_traces": []
        }

        result_step1 = asyncio.run(cinepilot_graph.execute(state_step1))
        self.assertTrue(result_step1.get("requires_approval"))
        self.assertIsNone(result_step1.get("confirmed_booking"))
        self.assertIn("Explicit Confirmation Required", result_step1["final_reply"])

        # Step 2: Now provide explicit user approval
        state_step2 = dict(result_step1)
        state_step2["user_approved"] = True
        state_step2["user_message"] = "Yes, I approve and confirm the booking."

        result_step2 = asyncio.run(cinepilot_graph.execute(state_step2))
        self.assertFalse(result_step2.get("requires_approval"))
        self.assertIsNotNone(result_step2.get("confirmed_booking"))
        self.assertEqual(result_step2["confirmed_booking"]["status"], "confirmed")
        self.assertIn("Booking Confirmed!", result_step2["final_reply"])


if __name__ == "__main__":
    unittest.main()
