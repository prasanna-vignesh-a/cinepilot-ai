"""
Main API Router for CinePilot AI.
Aggregates all functional domain routers under the /api/v1 prefix.
"""

from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.chat import router as chat_router
from app.api.movies import router as movies_router
from app.api.shows import router as shows_router
from app.api.seats import router as seats_router
from app.api.bookings import router as bookings_router
from app.api.watches import router as watches_router
from app.api.observability import router as obs_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(chat_router)
api_router.include_router(movies_router)
api_router.include_router(shows_router)
api_router.include_router(seats_router)
api_router.include_router(bookings_router)
api_router.include_router(watches_router)
api_router.include_router(obs_router)
