"""
Pydantic Schemas for API Requests and Responses.
"""

from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    providers: Dict[str, bool] = Field(default_factory=dict)
    active_watches: int = 0


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    city: Optional[str] = "Bangalore"
    user_id: Optional[str] = "user_default"


class AgentStepTrace(BaseModel):
    agent_name: str
    action: str
    status: str  # "started", "completed", "skipped", "error"
    duration_ms: float = 0.0
    details: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    intent: Optional[Dict[str, Any]] = None
    missing_fields: List[str] = Field(default_factory=list)
    movies: List[Dict[str, Any]] = Field(default_factory=list)
    showtimes: List[Dict[str, Any]] = Field(default_factory=list)
    seat_map: Optional[Dict[str, Any]] = None
    seat_recommendations: List[Dict[str, Any]] = Field(default_factory=list)
    recommendations: List[Dict[str, Any]] = Field(default_factory=list)
    requires_approval: bool = False
    booking_session: Optional[Dict[str, Any]] = None
    confirmed_booking: Optional[Dict[str, Any]] = None
    agent_traces: List[AgentStepTrace] = Field(default_factory=list)


class MovieSearchRequest(BaseModel):
    city: str = "Bangalore"
    query: Optional[str] = None
    language: Optional[str] = None
    genre: Optional[str] = None
    format: Optional[str] = None


class ShowSearchRequest(BaseModel):
    city: str = "Bangalore"
    movie_id: Optional[str] = None
    movie_title: Optional[str] = None
    date: Optional[str] = None  # YYYY-MM-DD
    neighbourhood: Optional[str] = None
    time_after: Optional[str] = None  # e.g., "18:00"
    time_before: Optional[str] = None # e.g., "22:00"
    screen_format: Optional[str] = None
    max_budget: Optional[float] = None


class SeatRecommendationRequest(BaseModel):
    show_id: str
    required_seats: int = 2
    seat_position_preference: str = "centre"  # "centre", "back", "front", "any"
    preferred_category: Optional[str] = None   # "Classic", "Prime", "Recliner"
    max_budget_per_ticket: Optional[float] = None
    accessibility_required: bool = False
    allow_split: bool = True


class BookingPrepareRequest(BaseModel):
    show_id: str
    seats: List[str]  # e.g. ["E8", "E9", "E10"]
    user_id: Optional[str] = "user_default"
    user_email: Optional[str] = "user@example.com"
    user_phone: Optional[str] = "+919876543210"


class BookingConfirmRequest(BaseModel):
    session_id: str
    user_approved: bool = True
    idempotency_key: Optional[str] = None


class WatchCreateRequest(BaseModel):
    movie_title: str
    city: str = "Bangalore"
    date: str
    theatre_name: Optional[str] = None
    preferred_time_range: Optional[str] = None
    required_seats: int = 2
    seat_preference: str = "centre"
    max_budget_per_ticket: Optional[float] = None
    user_id: Optional[str] = "user_default"
