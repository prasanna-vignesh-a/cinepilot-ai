"""
Movie Discovery Endpoints.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional, Dict, Any

from app.schemas.api import MovieSearchRequest
from app.providers.registry import provider_registry
from app.repositories.store import store

router = APIRouter(prefix="/movies", tags=["Movies"])


@router.post("/search")
async def search_movies(req: MovieSearchRequest) -> List[Dict[str, Any]]:
    """Search currently playing movies across providers."""
    movies = await provider_registry.search_movies_all(city=req.city, query=req.query)
    if req.language:
        movies = [m for m in movies if req.language.lower() in m.language.lower()]
    if req.genre:
        movies = [m for m in movies if any(req.genre.lower() in g.lower() for g in m.genre)]
    if req.format:
        movies = [m for m in movies if any(req.format.lower() in f.lower() for f in m.available_formats)]
    return [m.to_dict() for m in movies]


@router.get("/{movie_id}")
async def get_movie_by_id(movie_id: str) -> Dict[str, Any]:
    """Retrieve full movie details, certification, duration, cast, and formats."""
    movie = store.movies.get(movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie.to_dict()
