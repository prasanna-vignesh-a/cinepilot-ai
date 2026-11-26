"""
Domain Models for CinePilot AI.
Provides rich, typed entities for movies, theatres, shows, seats, recommendations, and bookings.
"""

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Dict, Optional, Any
from datetime import datetime, date, time
import uuid


class SeatStatus(str, Enum):
    AVAILABLE = "available"
    BOOKED = "booked"
    HELD = "held"
    ACCESSIBLE = "accessible"
    UNKNOWN = "unknown"


class SeatCategory(str, Enum):
    CLASSIC = "Classic"
    PRIME = "Prime"
    RECLINER = "Recliner"
    VIP = "VIP"


class ScreenFormat(str, Enum):
    STANDARD_2D = "2D"
    STANDARD_3D = "3D"
    IMAX_2D = "IMAX 2D"
    IMAX_3D = "IMAX 3D"
    FOUR_DX = "4DX"
    DOLBY_ATMOS = "Dolby Atmos"
    ICE = "ICE"


class BookingStatus(str, Enum):
    INITIALIZED = "initialized"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    PROCESSING = "processing"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class RecommendationStrategy(str, Enum):
    BEST_OVERALL = "best_overall"
    CHEAPEST = "cheapest"
    BEST_SEATS = "best_seats"
    CLOSEST_THEATRE = "closest_theatre"
    BEST_FORMAT = "best_format"
    BEST_TIME_MATCH = "best_time_match"


class ProviderCapability(str, Enum):
    SEARCH_MOVIES = "search_movies"
    SEARCH_SHOWS = "search_shows"
    GET_SEAT_MAP = "get_seat_map"
    DIRECT_BOOKING = "direct_booking"
    CHECKOUT_HANDOFF = "checkout_handoff"
    CANCEL_BOOKING = "cancel_booking"


@dataclass
class Movie:
    id: str
    title: str
    synopsis: str
    language: str
    genre: List[str]
    certification: str  # U, UA, A, R
    duration_minutes: int
    rating: float  # e.g., 8.8
    poster_url: str
    available_formats: List[str] = field(default_factory=list)
    release_date: Optional[str] = None
    cast: List[str] = field(default_factory=list)
    director: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Theatre:
    id: str
    name: str
    chain: str  # PVR, INOX, Cinepolis, etc.
    address: str
    neighbourhood: str
    city: str
    latitude: float
    longitude: float
    distance_km: float = 0.0
    rating: float = 4.5
    amenities: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Showtime:
    id: str
    provider: str  # bookmyshow, district, simulator
    provider_show_id: str
    movie_id: str
    movie_title: str
    theatre_id: str
    theatre_name: str
    screen_name: str
    screen_format: str
    language: str
    show_date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    end_time: str    # HH:MM
    min_price: float
    max_price: float
    availability_status: str  # "AVAILABLE", "FILLING_FAST", "ALMOST_FULL", "SOLD_OUT"
    theatre_distance_km: float = 0.0
    theatre_rating: float = 4.5
    checkout_url: Optional[str] = None
    amenities: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Seat:
    row: str  # e.g., 'A', 'B', 'C'
    number: str  # e.g., '1', '2', '10'
    column_index: int  # 0-indexed physical coordinate on grid
    category: str  # Classic, Prime, Recliner
    price: float
    status: SeatStatus = SeatStatus.AVAILABLE
    is_accessible: bool = False
    is_aisle: bool = False

    @property
    def seat_id(self) -> str:
        return f"{self.row}{self.number}"

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["seat_id"] = self.seat_id
        d["status"] = self.status.value if isinstance(self.status, SeatStatus) else self.status
        return d


@dataclass
class SeatMap:
    show_id: str
    theatre_name: str
    screen_name: str
    total_rows: int
    total_columns: int
    rows: List[str]  # e.g. ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'J', 'K']
    seats_by_row: Dict[str, List[Seat]]
    category_prices: Dict[str, float]
    aisle_columns: List[int] = field(default_factory=list)
    available_count: int = 0
    booked_count: int = 0
    held_count: int = 0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "show_id": self.show_id,
            "theatre_name": self.theatre_name,
            "screen_name": self.screen_name,
            "total_rows": self.total_rows,
            "total_columns": self.total_columns,
            "rows": self.rows,
            "seats_by_row": {
                row: [s.to_dict() for s in seats]
                for row, seats in self.seats_by_row.items()
            },
            "category_prices": self.category_prices,
            "aisle_columns": self.aisle_columns,
            "available_count": self.available_count,
            "booked_count": self.booked_count,
            "held_count": self.held_count,
            "timestamp": self.timestamp
        }


@dataclass
class ContiguousSeatBlock:
    row: str
    seats: List[str]  # e.g. ['8', '9', '10']
    seat_ids: List[str]  # e.g. ['E8', 'E9', 'E10']
    column_indices: List[int]
    category: str
    unit_price: float
    total_price: float
    score: float  # 0.0 to 1.0 (higher is better)
    reason: str
    is_split: bool = False
    split_note: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ShowRecommendation:
    rank: int
    strategy: RecommendationStrategy
    show: Showtime
    best_seat_block: Optional[ContiguousSeatBlock]
    total_cost: float
    match_score: float  # 0.0 - 1.0
    explanation: str
    highlights: List[str] = field(default_factory=list)
    trade_offs: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rank": self.rank,
            "strategy": self.strategy.value if isinstance(self.strategy, RecommendationStrategy) else self.strategy,
            "show": self.show.to_dict(),
            "best_seat_block": self.best_seat_block.to_dict() if self.best_seat_block else None,
            "total_cost": self.total_cost,
            "match_score": self.match_score,
            "explanation": self.explanation,
            "highlights": self.highlights,
            "trade_offs": self.trade_offs
        }


@dataclass
class BookingSession:
    id: str
    provider: str
    show_id: str
    movie_title: str
    theatre_name: str
    showtime: str
    show_date: str
    screen_name: str
    screen_format: str
    seats: List[str]
    seat_category: str
    unit_price: float
    base_amount: float
    convenience_fee: float
    tax_amount: float
    total_amount: float
    currency: str = "INR"
    status: BookingStatus = BookingStatus.INITIALIZED
    user_id: str = "user_default"
    user_email: str = ""
    user_phone: str = ""
    idempotency_key: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    expires_at: Optional[str] = None
    confirmed_at: Optional[str] = None
    provider_reference: Optional[str] = None
    qr_code_data: Optional[str] = None
    official_checkout_url: Optional[str] = None
    audit_notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["status"] = self.status.value if isinstance(self.status, BookingStatus) else self.status
        return d


@dataclass
class AvailabilityWatch:
    id: str
    user_id: str
    movie_id: str
    movie_title: str
    city: str
    date: str
    theatre_id: Optional[str] = None
    theatre_name: Optional[str] = None
    preferred_time_range: Optional[str] = None  # e.g. "after 18:00"
    required_seats: int = 2
    seat_preference: str = "centre"
    max_budget_per_ticket: Optional[float] = None
    is_active: bool = True
    notified: bool = False
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    expires_at: Optional[str] = None
    notification_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
