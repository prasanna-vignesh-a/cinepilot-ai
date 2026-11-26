"""
Typed State Definitions for CinePilot Multi-Agent Orchestration.
"""

from typing import List, Dict, Optional, Any, TypedDict
from dataclasses import dataclass, field


class CinePilotState(TypedDict, total=False):
    """Shared state dictionary passed across LangGraph nodes."""
    conversation_id: str
    user_id: str
    user_message: str
    messages: List[Dict[str, str]]

    # Intent extraction
    extracted_preferences: Dict[str, Any]
    missing_fields: List[str]
    intent_confidence: float
    is_clarification_needed: bool

    # Discovery & research
    planned_steps: List[str]
    movies: List[Dict[str, Any]]
    showtimes: List[Dict[str, Any]]

    # Seat intelligence & recommendation
    selected_show_id: Optional[str]
    seat_map: Optional[Dict[str, Any]]
    seat_recommendations: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]

    # Booking & safety workflow
    selected_seats: List[str]
    requires_approval: bool
    user_approved: Optional[bool]
    booking_session: Optional[Dict[str, Any]]
    confirmed_booking: Optional[Dict[str, Any]]

    # Observability & messaging
    agent_traces: List[Dict[str, Any]]
    final_reply: str
