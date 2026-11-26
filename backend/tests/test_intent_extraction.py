"""
Unit Tests for Intent & Planning Agent.
Verifies natural-language extraction, budget math, preference resolution, and missing field detection.
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agents.intent_agent import IntentAndPlanningAgent
from app.orchestration.state import CinePilotState


class TestIntentAndPlanningAgent(unittest.TestCase):

    def setUp(self):
        self.agent = IntentAndPlanningAgent()

    def test_benchmark_example_extraction(self):
        """
        Verify the benchmark query from prompt Section 1:
        'I want to watch a movie in Bangalore this Saturday evening. Find a theatre near Brookefield,
        preferably after 6 PM. We are three people. Our budget is ₹1,000 in total. I prefer centre seats, slightly behind the middle.'
        """
        state: CinePilotState = {
            "conversation_id": "test_conv_1",
            "user_id": "user_1",
            "user_message": (
                "I want to watch a movie in Bangalore this Saturday evening. "
                "Find a theatre near Brookefield, preferably after 6 PM. "
                "We are three people. Our budget is ₹1,000 in total. "
                "I prefer centre seats, slightly behind the middle."
            ),
            "messages": [],
            "extracted_preferences": {},
            "agent_traces": []
        }

        result = self.agent.run(state)
        prefs = result["extracted_preferences"]

        self.assertEqual(prefs.get("city"), "Bangalore")
        self.assertEqual(prefs.get("neighbourhood"), "Brookefield")
        self.assertEqual(prefs.get("party_size"), 3)
        self.assertEqual(prefs.get("total_budget"), 1000.0)
        self.assertAlmostEqual(prefs.get("max_budget_per_ticket"), 333.33, places=1)
        self.assertEqual(prefs.get("time_after"), "18:00")
        self.assertEqual(prefs.get("seat_position"), "centre")
        self.assertIn("behind the middle", prefs.get("seat_position_detail", "").lower())
        self.assertFalse(result["is_clarification_needed"])
        self.assertIn("MovieDiscoveryAgent", result["planned_steps"])

    def test_movie_specific_query_with_format(self):
        """Test extraction for 'Book 2 tickets for Dune 2 in IMAX in Koramangala today after 7 PM'."""
        state: CinePilotState = {
            "conversation_id": "test_conv_2",
            "user_id": "user_2",
            "user_message": "Book 2 tickets for Dune 2 in IMAX in Koramangala today after 7 PM",
            "messages": [],
            "extracted_preferences": {},
            "agent_traces": []
        }

        result = self.agent.run(state)
        prefs = result["extracted_preferences"]

        self.assertEqual(prefs.get("movie_title"), "Dune: Part Two")
        self.assertEqual(prefs.get("party_size"), 2)
        self.assertEqual(prefs.get("format"), "IMAX")
        self.assertEqual(prefs.get("neighbourhood"), "Koramangala")
        self.assertEqual(prefs.get("time_after"), "19:00")

    def test_greeting_triggers_clarification(self):
        """Verify that a standalone greeting ('Hello') asks for clarification."""
        state: CinePilotState = {
            "conversation_id": "test_conv_3",
            "user_id": "user_3",
            "user_message": "Hello",
            "messages": [],
            "extracted_preferences": {},
            "agent_traces": []
        }

        result = self.agent.run(state)
        self.assertTrue(result["is_clarification_needed"])
        self.assertTrue(len(result["missing_fields"]) > 0)

    def test_confirmation_intent(self):
        """Verify confirmation phrases trigger CONFIRM_BOOKING action."""
        state: CinePilotState = {
            "conversation_id": "test_conv_4",
            "user_id": "user_4",
            "user_message": "Yes, please confirm booking for these seats",
            "messages": [],
            "extracted_preferences": {},
            "agent_traces": []
        }

        result = self.agent.run(state)
        self.assertEqual(result["extracted_preferences"].get("intent_action"), "CONFIRM_BOOKING")
        self.assertTrue(result.get("user_approved"))


if __name__ == "__main__":
    unittest.main()
