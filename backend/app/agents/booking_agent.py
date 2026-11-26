"""
Booking & Safety Agent for CinePilot AI.
Enforces human-in-the-loop approval barriers, prevents duplicate bookings with idempotency,
manages seat locks, and completes verified bookings or provider checkout handoffs.
"""

import time
from app.agents.base import BaseAgent
from app.orchestration.state import CinePilotState
from app.repositories.store import store
from app.models.domain import BookingStatus


class BookingSafetyAgent(BaseAgent):
    """Guards booking lifecycle: enforces explicit approval before any irreversible booking action."""

    def __init__(self):
        super().__init__(name="Booking & Safety Agent")

    async def run_async(self, state: CinePilotState) -> CinePilotState:
        start_time = time.time()
        show_id = state.get("selected_show_id")
        seats = state.get("selected_seats", [])
        user_approved = state.get("user_approved", False)
        existing_session = state.get("booking_session")

        if not show_id or not seats:
            self.record_trace(
                state=state,
                action="process_booking",
                status="skipped",
                start_time=start_time,
                details={"reason": "Missing show_id or selected seats"}
            )
            return state

        # Step 1: Initialize or retrieve booking session
        if not existing_session:
            try:
                session = store.create_booking_session(
                    show_id=show_id,
                    seats=seats,
                    user_id=state.get("user_id", "user_default")
                )
                state["booking_session"] = session.to_dict()
                existing_session = session.to_dict()
            except Exception as e:
                state["final_reply"] = f"Unable to hold seats for booking: {str(e)}"
                self.record_trace(
                    state=state,
                    action="prepare_session",
                    status="error",
                    start_time=start_time,
                    details={"error": str(e)}
                )
                return state

        # Step 2: Safety Check — Is explicit user approval granted?
        if not user_approved:
            # STOP and require explicit user confirmation
            state["requires_approval"] = True
            total = existing_session["total_amount"]
            seats_str = ", ".join(seats)
            movie = existing_session["movie_title"]
            theatre = existing_session["theatre_name"]
            showtime = existing_session["showtime"]

            state["final_reply"] = (
                f"### Booking Review & Explicit Confirmation Required\n\n"
                f"Please verify your ticket summary before we proceed:\n\n"
                f"• **Movie:** {movie}\n"
                f"• **Theatre:** {theatre}\n"
                f"• **Showtime:** {showtime} ({existing_session['show_date']})\n"
                f"• **Selected Seats:** {seats_str} ({existing_session['seat_category']})\n"
                f"• **Base Ticket Amount:** ₹{existing_session['base_amount']:0.2f}\n"
                f"• **Convenience Fee & GST (18%):** ₹{(existing_session['convenience_fee'] + existing_session['tax_amount']):0.2f}\n"
                f"• **Total Payable:** **₹{total:0.2f}**\n\n"
                f"Seats are currently held for 10 minutes. Click **'Approve & Complete Booking'** or type **'Confirm'** to finalize."
            )

            self.record_trace(
                state=state,
                action="request_approval",
                status="awaiting_user_approval",
                start_time=start_time,
                details={"session_id": existing_session["id"], "total": total}
            )
            return state

        # Step 3: User HAS explicitly approved! Finalize verified booking or official checkout handoff
        try:
            confirmed_session = store.confirm_booking(
                session_id=existing_session["id"],
                idempotency_key=existing_session["idempotency_key"]
            )
            state["confirmed_booking"] = confirmed_session.to_dict()
            state["requires_approval"] = False

            seats_str = ", ".join(confirmed_session.seats)
            state["final_reply"] = (
                f"## Booking Confirmed! 🎉\n\n"
                f"Your tickets for **{confirmed_session.movie_title}** are confirmed and verified.\n\n"
                f"• **Booking Reference:** `{confirmed_session.provider_reference}`\n"
                f"• **Theatre:** {confirmed_session.theatre_name} ({confirmed_session.screen_name})\n"
                f"• **Showtime:** {confirmed_session.showtime} on {confirmed_session.show_date}\n"
                f"• **Seats:** {seats_str} ({confirmed_session.seat_category})\n"
                f"• **Total Paid:** ₹{confirmed_session.total_amount:0.2f}\n\n"
                f"Official provider confirmation and verified barcode are ready in your ticket view."
            )

            self.record_trace(
                state=state,
                action="complete_booking",
                status="confirmed",
                start_time=start_time,
                details={"provider_ref": confirmed_session.provider_reference}
            )
        except Exception as e:
            state["final_reply"] = f"Booking confirmation encountered an error: {str(e)}"
            self.record_trace(
                state=state,
                action="complete_booking",
                status="error",
                start_time=start_time,
                details={"error": str(e)}
            )

        return state
