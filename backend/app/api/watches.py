"""
Availability Watchlist & Notifications Endpoints.
"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any

from app.schemas.api import WatchCreateRequest
from app.services.watch_service import watch_service

router = APIRouter(prefix="/watches", tags=["Watchlist"])


@router.post("")
async def create_seat_watch(req: WatchCreateRequest) -> Dict[str, Any]:
    """Create a monitoring watch for sold-out shows or preferred contiguous seats."""
    watch = watch_service.create_watch(
        movie_title=req.movie_title,
        city=req.city,
        show_date=req.date,
        theatre_name=req.theatre_name,
        preferred_time_range=req.preferred_time_range,
        required_seats=req.required_seats,
        seat_preference=req.seat_preference,
        max_budget_per_ticket=req.max_budget_per_ticket,
        user_id=req.user_id or "user_default"
    )
    return {
        "status": "watch_created",
        "message": f"Now watching for {req.required_seats} seats for {req.movie_title}.",
        "watch": watch.to_dict()
    }


@router.get("")
async def list_seat_watches(user_id: str = "user_default") -> List[Dict[str, Any]]:
    """List active seat availability watchers."""
    watches = watch_service.list_watches(user_id=user_id)
    return [w.to_dict() for w in watches]


@router.delete("/{watch_id}")
async def cancel_seat_watch(watch_id: str) -> Dict[str, Any]:
    """Deactivate an availability watch."""
    success = watch_service.delete_watch(watch_id)
    if not success:
        raise HTTPException(status_code=404, detail="Watch not found")
    return {"status": "watch_cancelled", "watch_id": watch_id}


@router.get("/notifications")
async def check_watch_notifications() -> List[Dict[str, Any]]:
    """Evaluate active watchers and retrieve triggered notifications."""
    return watch_service.evaluate_active_watches()
