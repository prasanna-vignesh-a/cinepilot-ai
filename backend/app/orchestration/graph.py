"""
LangGraph Multi-Agent Workflow Engine for CinePilot AI.
Implements the explicit state machine, conditional routing, and human-in-the-loop barriers.
"""

import asyncio
from typing import Dict, Any, Optional

from app.orchestration.state import CinePilotState
from app.agents.intent_agent import IntentAndPlanningAgent
from app.agents.movie_discovery_agent import MovieDiscoveryAgent
from app.agents.showtime_agent import ShowtimeResearchAgent
from app.agents.seat_agent import SeatIntelligenceAgent
from app.agents.recommendation_agent import RecommendationAgent
from app.agents.booking_agent import BookingSafetyAgent
from app.core.logging import get_logger

logger = get_logger("WorkflowEngine")


class CinePilotWorkflowGraph:
    """Explicit state-machine orchestrator coordinating multi-agent movie booking workflows."""

    def __init__(self):
        self.intent_agent = IntentAndPlanningAgent()
        self.movie_agent = MovieDiscoveryAgent()
        self.showtime_agent = ShowtimeResearchAgent()
        self.seat_agent = SeatIntelligenceAgent()
        self.recommendation_agent = RecommendationAgent()
        self.booking_agent = BookingSafetyAgent()

    async def execute(self, state: CinePilotState) -> CinePilotState:
        """
        Executes the state machine:
        1. Intent parsing & preference extraction
        2. Conditional Branch: Clarification check
        3. Parallel Movie & Showtime Research
        4. Seat Intelligence & Contiguous Block Detection
        5. Recommendation Ranking & Explanation
        6. Conditional Branch: Booking Intent & Human Approval Gate
        """
        logger.info(f"Initiating workflow execution for conversation: {state.get('conversation_id')}")

        # Node 1: Intent & Planning
        state = self.intent_agent.run(state)

        # Conditional Edge: Missing information / Greeting clarification
        if state.get("is_clarification_needed"):
            state["final_reply"] = (
                "👋 Hello! I am **CinePilot AI**, your intelligent movie booking concierge.\n\n"
                "Tell me what you'd like to watch! For example:\n"
                "• *'Find a movie in Bangalore this Saturday evening near Brookefield after 6 PM for 3 people under ₹1000.'*\n"
                "• *'Best IMAX Dune 2 shows today with center seats.'*\n"
                "• *'Cheapest evening shows for Interstellar in Koramangala.'*"
            )
            return state

        # Node 2 & 3: Parallel Movie Discovery & Showtime Research
        # Execute concurrently across providers
        movie_task = self.movie_agent.run_async(state)
        showtime_task = self.showtime_agent.run_async(state)
        await asyncio.gather(movie_task, showtime_task)

        # Node 4: Seat Intelligence Engine
        state = await self.seat_agent.run_async(state)

        # Node 5: Multi-Strategy Recommendation Ranking
        state = await self.recommendation_agent.run_async(state)

        # Conditional Edge: If user wants to confirm or book
        action = state.get("extracted_preferences", {}).get("intent_action")
        if action in ("CONFIRM_BOOKING", "PREPARE_BOOKING") or state.get("user_approved") or state.get("booking_session"):
            state = await self.booking_agent.run_async(state)

        return state


# Singleton workflow graph instance
cinepilot_graph = CinePilotWorkflowGraph()
