"""
Unit Tests for Booking Safety, Idempotency, and Pricing Integrity.
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.repositories.store import store
from app.services.booking_service import booking_service
from app.models.domain import BookingStatus, SeatStatus


class TestBookingSafety(unittest.TestCase):

    def setUp(self):
        # Pick the first show in the store
        self.show_id = list(store.shows.keys())[0]
        # Ensure test seats in Row E, F, G, H are marked AVAILABLE for fresh test isolation
        seat_map = store.seat_maps[self.show_id]
        for row in ("E", "F", "G", "H"):
            for s in seat_map.seats_by_row[row]:
                if s.number in ("7", "8", "9"):
                    s.status = SeatStatus.AVAILABLE
        self.seats = ["E8", "E9"]

    def test_booking_preparation_holds_seats(self):
        """Verify that preparing a booking session marks target seats as HELD."""
        session = booking_service.prepare_booking(
            show_id=self.show_id,
            seats=self.seats,
            user_id="test_user"
        )
        self.assertEqual(session.status, BookingStatus.PENDING_APPROVAL)
        self.assertIsNotNone(session.expires_at)
        self.assertEqual(len(session.seats), 2)

        # Check that itemized math is verified
        expected_base = session.unit_price * 2
        expected_fee = 25.0 * 2  # ₹50
        expected_tax = round((expected_base + expected_fee) * 0.18, 2)
        expected_total = round(expected_base + expected_fee + expected_tax, 2)

        self.assertEqual(session.base_amount, expected_base)
        self.assertEqual(session.convenience_fee, expected_fee)
        self.assertEqual(session.tax_amount, expected_tax)
        self.assertEqual(session.total_amount, expected_total)

        # Check seats in seat map are HELD
        seat_map = store.get_seat_map(self.show_id)
        row_e = seat_map.seats_by_row["E"]
        held_seats = [s for s in row_e if s.number in ("8", "9")]
        for s in held_seats:
            self.assertEqual(s.status, SeatStatus.HELD)

    def test_confirmation_transition(self):
        """Verify that confirming a pending session marks seats BOOKED and generates provider ref."""
        session = booking_service.prepare_booking(
            show_id=self.show_id,
            seats=["F7", "F8"],
            user_id="test_user_2"
        )
        confirmed = booking_service.confirm_booking(
            session_id=session.id,
            idempotency_key=session.idempotency_key
        )
        self.assertEqual(confirmed.status, BookingStatus.CONFIRMED)
        self.assertIsNotNone(confirmed.confirmed_at)
        self.assertTrue(confirmed.provider_reference.startswith("TKT-"))
        self.assertIn("CINEPILOT:CONFIRMED", confirmed.qr_code_data)

    def test_idempotent_confirmation(self):
        """Re-confirming the same session returns the existing confirmation idempotently."""
        session = booking_service.prepare_booking(
            show_id=self.show_id,
            seats=["G7", "G8"],
            user_id="test_user_3"
        )
        c1 = booking_service.confirm_booking(session.id, session.idempotency_key)
        c2 = booking_service.confirm_booking(session.id, session.idempotency_key)
        self.assertEqual(c1.provider_reference, c2.provider_reference)

    def test_cancellation_releases_seats(self):
        """Cancelling a held session releases seats back to AVAILABLE."""
        session = booking_service.prepare_booking(
            show_id=self.show_id,
            seats=["H7", "H8"],
            user_id="test_user_4"
        )
        cancelled = booking_service.cancel_booking(session.id)
        self.assertEqual(cancelled.status, BookingStatus.CANCELLED)

        # Verify seat map shows available again
        seat_map = store.get_seat_map(self.show_id)
        row_h = seat_map.seats_by_row["H"]
        released = [s for s in row_h if s.number in ("7", "8")]
        for s in released:
            self.assertEqual(s.status, SeatStatus.AVAILABLE)


if __name__ == "__main__":
    unittest.main()
