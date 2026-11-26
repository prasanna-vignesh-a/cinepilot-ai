"""
Seat Intelligence & Recommendation Endpoints.
"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any

from app.schemas.api import SeatRecommendationRequest
from app.seat_engine.engine import seat_engine
from app.repositories.store import store

router = APIRouter(prefix="/seats", tags=["Seats"])


@router.post("/recommend")
async def recommend_seats(req: SeatRecommendationRequest) -> Dict[str, Any]:
    """
    Evaluates seat map and returns top ranked contiguous and split seat blocks.
    Deterministic, aisle-aware geometric scoring.
    """
    seat_map = store.get_seat_map(req.show_id)
    if not seat_map:
        raise HTTPException(status_code=404, detail="Seat map not found")

    blocks = seat_engine.find_best_seats(
        seat_map=seat_map,
        required_seats=req.required_seats,
        position_preference=req.seat_position_preference,
        preferred_category=req.preferred_category,
        max_budget_per_ticket=req.max_budget_per_ticket,
        accessibility_required=req.accessibility_required,
        allow_split_fallback=req.allow_split,
        top_n=5
    )

    return {
        "show_id": req.show_id,
        "required_seats": req.required_seats,
        "block_found": len(blocks) > 0,
        "best_blocks": [b.to_dict() for b in blocks]
    }
