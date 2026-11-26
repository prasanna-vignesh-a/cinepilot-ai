"""
Showtime Search and Comparison Endpoints.
"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any

from app.schemas.api import ShowSearchRequest
from app.providers.registry import provider_registry
from app.recommendations.engine import recommendation_engine
from app.repositories.store import store

router = APIRouter(prefix="/shows", tags=["Shows"])


@router.post("/search")
async def search_shows(req: ShowSearchRequest) -> List[Dict[str, Any]]:
    """Search available shows across theatres and booking platforms."""
    shows = await provider_registry.search_shows_all(
        city=req.city,
        movie_title=req.movie_title,
        date_str=req.date,
        neighbourhood=req.neighbourhood
    )
    if req.time_after:
        shows = [s for s in shows if s.start_time >= req.time_after]
    if req.time_before:
        shows = [s for s in shows if s.start_time <= req.time_before]
    if req.screen_format:
        shows = [s for s in shows if req.screen_format.lower() in s.screen_format.lower()]
    if req.max_budget:
        shows = [s for s in shows if s.min_price <= req.max_budget]

    return [s.to_dict() for s in shows]


@router.get("/{show_id}")
async def get_show_by_id(show_id: str) -> Dict[str, Any]:
    """Retrieve verified showtime details."""
    show = store.shows.get(show_id)
    if not show:
        raise HTTPException(status_code=404, detail="Show not found")
    return show.to_dict()


@router.get("/{show_id}/seats")
async def get_show_seat_map(show_id: str) -> Dict[str, Any]:
    """Retrieve live 2D seat map with row structure, aisle gaps, and availability."""
    seat_map = await provider_registry.get_seat_map(show_id)
    if not seat_map:
        raise HTTPException(status_code=404, detail="Seat map not found for this show")
    return seat_map.to_dict()


@router.post("/compare")
async def compare_shows(req: ShowSearchRequest) -> List[Dict[str, Any]]:
    """Generates cross-platform comparison matrix."""
    shows = await provider_registry.search_shows_all(
        city=req.city,
        movie_title=req.movie_title,
        date_str=req.date,
        neighbourhood=req.neighbourhood
    )
    return recommendation_engine.build_comparison_matrix(shows)
