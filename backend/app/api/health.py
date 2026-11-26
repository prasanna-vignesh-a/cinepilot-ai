"""
Health Check Endpoint for CinePilot AI.
"""

from fastapi import APIRouter
from app.schemas.api import HealthResponse
from app.providers.registry import provider_registry
from app.repositories.store import store

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def check_health():
    """Verify backend health, provider connectivity, and watcher state."""
    status_map = {
        p_id: p_info["is_healthy"]
        for p_id, p_info in provider_registry.get_provider_status().items()
    }
    active_watches = len([w for w in store.watches.values() if w.is_active])

    return HealthResponse(
        status="ok",
        version="1.0.0",
        providers=status_map,
        active_watches=active_watches
    )
