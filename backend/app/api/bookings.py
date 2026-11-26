"""
Booking & Safety Endpoints.
Guarantees human approval barrier, prevents duplicate bookings, and reports verified tickets.
"""

from fastapi import APIRouter, HTTPException, Header
from typing import Dict, Any, Optional

from app.schemas.api import BookingPrepareRequest, BookingConfirmRequest
from app.services.booking_service import booking_service

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("/prepare")
async def prepare_booking(req: BookingPrepareRequest) -> Dict[str, Any]:
    """
    Step 1: Holds seats for 10 minutes and generates itemized cost breakdown.
    Requires explicit confirmation before ticketing.
    """
    try:
        session = booking_service.prepare_booking(
            show_id=req.show_id,
            seats=req.seats,
            user_id=req.user_id or "user_default",
            user_email=req.user_email or "",
            user_phone=req.user_phone or ""
        )
        return {
            "status": "pending_approval",
            "message": "Seats held successfully. Explicit user confirmation required to finalize.",
            "booking_session": session.to_dict()
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Booking preparation failed: {str(e)}")


@router.post("/confirm")
async def confirm_booking(
    req: BookingConfirmRequest,
    idempotency_key: Optional[str] = Header(None)
) -> Dict[str, Any]:
    """
    Step 2: Explicit human approval action.
    Locks verified booking or returns official provider checkout handoff.
    """
    if not req.user_approved:
        raise HTTPException(
            status_code=400,
            detail="Booking cannot proceed without explicit user confirmation."
        )

    key = req.idempotency_key or idempotency_key
    try:
        confirmed = booking_service.confirm_booking(
            session_id=req.session_id,
            idempotency_key=key
        )
        return {
            "status": "confirmed",
            "message": "Booking confirmed with verified provider reference.",
            "confirmed_booking": confirmed.to_dict()
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Confirmation failed: {str(e)}")


@router.get("/{booking_id}")
async def get_booking_details(booking_id: str) -> Dict[str, Any]:
    """Retrieve verified ticket and booking status."""
    booking = booking_service.get_booking(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking reference not found")
    return booking.to_dict()


@router.post("/{booking_id}/cancel")
async def cancel_booking(booking_id: str) -> Dict[str, Any]:
    """Cancels held booking session and releases seats."""
    try:
        cancelled = booking_service.cancel_booking(booking_id)
        return {
            "status": "cancelled",
            "message": "Booking session released.",
            "booking": cancelled.to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
