"""
Base Agent Module for CinePilot AI.
Provides lifecycle management, performance tracking, and standardized trace recording.
"""

import time
from typing import Dict, Any, Optional
from app.core.logging import get_logger


class BaseAgent:
    """Base class for all CinePilot specialized agents."""

    def __init__(self, name: str):
        self.name = name
        self.logger = get_logger(name)

    def record_trace(
        self,
        state: Dict[str, Any],
        action: str,
        status: str,
        start_time: float,
        details: Optional[Dict[str, Any]] = None
    ):
        """Appends an execution trace entry to the shared state."""
        duration_ms = round((time.time() - start_time) * 1000, 2)
        trace_entry = {
            "agent_name": self.name,
            "action": action,
            "status": status,
            "duration_ms": duration_ms,
            "details": details or {}
        }
        if "agent_traces" not in state:
            state["agent_traces"] = []
        state["agent_traces"].append(trace_entry)
        self.logger.info(f"[{action}] {status} in {duration_ms}ms")
