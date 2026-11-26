"""
Agent Observability & Audit Log Endpoints.
"""

from fastapi import APIRouter
from typing import List, Dict, Any

from app.providers.registry import provider_registry
from app.repositories.store import store

router = APIRouter(prefix="/observability", tags=["Observability"])


@router.get("/providers")
async def get_providers_status() -> Dict[str, Any]:
    """Exposes real-time provider health, circuit breaker state, and capabilities."""
    return provider_registry.get_provider_status()


@router.get("/audit-logs")
async def get_audit_trail() -> List[Dict[str, Any]]:
    """Complete immutable audit log of booking preparations, approvals, and confirmations."""
    return store.audit_logs[-50:]  # Return last 50 events
