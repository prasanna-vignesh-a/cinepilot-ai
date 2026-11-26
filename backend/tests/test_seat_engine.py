"""
Unit Tests for Seat Intelligence Engine.
Verifies contiguous detection, aisle gap handling, geometric scoring, and split fallbacks.
"""

import unittest
import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.models.domain import Seat, SeatMap, SeatStatus, SeatCategory
from app.seat_engine.engine import SeatIntelligenceEngine
from app.seat_engine.scoring import SeatScoringModel


class TestSeatIntelligenceEngine(unittest.TestCase):

    def setUp(self):
        self.engine = SeatIntelligenceEngine()

        # Build a synthetic test seat map: 5 rows (A-E), 10 columns, aisle at col 5 (between col 5 and col 6)
        # Note: 0-indexed columns 0, 1, 2, 3, 4 | aisle | 5, 6, 7, 8, 9
        self.total_rows = 5
        self.total_cols = 10
        self.row_names = ["A", "B", "C", "D", "E"]
        self.aisle_cols = [5]  # gap after index 4 / seat 5

        seats_by_row = {}
        for r_idx, r_name in enumerate(self.row_names):
            seats_by_row[r_name] = []
            for c in range(1, self.total_cols + 1):
                col_idx = c - 1
                seat = Seat(
                    row=r_name,
                    number=str(c),
                    column_index=col_idx,
                    category="Prime" if r_idx >= 2 else "Classic",
                    price=250.0 if r_idx >= 2 else 180.0,
                    status=SeatStatus.AVAILABLE,
                    is_accessible=False,
                    is_aisle=(c in (5, 6))
                )
                seats_by_row[r_name].append(seat)

        self.test_map = SeatMap(
            show_id="test_show_1",
            theatre_name="Test Cinema",
            screen_name="Screen 1",
            total_rows=self.total_rows,
            total_columns=self.total_cols,
            rows=self.row_names,
            seats_by_row=seats_by_row,
            category_prices={"Classic": 180.0, "Prime": 250.0},
            aisle_columns=self.aisle_cols,
            available_count=50,
            booked_count=0,
            held_count=0
        )

    def test_find_contiguous_seats_normal(self):
        """Test finding 3 contiguous seats in the ideal sweet spot (Row C or D, center)."""
        blocks = self.engine.find_best_seats(
            seat_map=self.test_map,
            required_seats=3,
            position_preference="centre",
            top_n=3
        )
        self.assertTrue(len(blocks) > 0)
        top_block = blocks[0]
        self.assertEqual(len(top_block.seats), 3)
        self.assertFalse(top_block.is_split)
        self.assertTrue(top_block.score > 0.70)
        self.assertIn("Centrally aligned", top_block.reason)

    def test_aisle_gap_awareness(self):
        """
        Verify that a candidate block NEVER spans across an aisle gap.
        Seat 5 and Seat 6 have an aisle gap between them (aisle_column = 5).
        Therefore, seats ['4', '5', '6'] or ['5', '6', '7'] must NEVER be returned!
        """
        blocks = self.engine.find_best_seats(
            seat_map=self.test_map,
            required_seats=3,
            top_n=20
        )
        for b in blocks:
            if not b.is_split:
                seat_nums = [int(s) for s in b.seats]
                # If block contains seat 5, it cannot also contain seat 6 because of the aisle gap
                self.assertFalse(
                    5 in seat_nums and 6 in seat_nums,
                    f"Aisle gap violated! Block {b.seats} crosses aisle between col 5 and 6."
                )

    def test_booked_seats_skipped(self):
        """Verify that seats with status BOOKED are never included in contiguous blocks."""
        # Mark Row C seat 8 as BOOKED
        for s in self.test_map.seats_by_row["C"]:
            if s.number == "8":
                s.status = SeatStatus.BOOKED

        blocks = self.engine.find_best_seats(
            seat_map=self.test_map,
            required_seats=3,
            top_n=20
        )
        for b in blocks:
            if b.row == "C":
                self.assertNotIn("8", b.seats, "Booked seat 8 was mistakenly included in block!")

    def test_horizontal_scoring_center_preference(self):
        """Verify center seats score higher horizontally than edge seats."""
        center_score = SeatScoringModel.calculate_horizontal_score([4, 5], 10)
        edge_score = SeatScoringModel.calculate_horizontal_score([0, 1], 10)
        self.assertGreater(center_score, edge_score)

    def test_vertical_depth_preferences(self):
        """Verify vertical preference scores correctly for front, centre, and back."""
        # 5 rows: row 0 (front), row 3 (slightly behind mid), row 4 (back)
        front_score_for_front_pref = SeatScoringModel.calculate_vertical_score(0, 5, "front")
        back_score_for_front_pref = SeatScoringModel.calculate_vertical_score(4, 5, "front")
        self.assertGreater(front_score_for_front_pref, back_score_for_front_pref)

        center_score_for_center_pref = SeatScoringModel.calculate_vertical_score(3, 5, "centre")
        front_score_for_center_pref = SeatScoringModel.calculate_vertical_score(0, 5, "centre")
        self.assertGreater(center_score_for_center_pref, front_score_for_center_pref)

    def test_split_group_fallback(self):
        """
        When contiguous blocks of required size (e.g. 4) are impossible because
        the longest contiguous stretch is 2, verify that split seating combinations are generated.
        """
        # Set rows to have at most 2 contiguous seats available (e.g., 1-2 avail, 3 booked, 4-5 avail)
        for row_seats in self.test_map.seats_by_row.values():
            for idx, s in enumerate(row_seats):
                # Book seat at index 2 (seat 3), seat at index 5 (seat 6)
                if idx in (2, 5, 8):
                    s.status = SeatStatus.BOOKED

        # Request 4 seats: no single contiguous block of 4 exists
        blocks = self.engine.find_best_seats(
            seat_map=self.test_map,
            required_seats=4,
            allow_split_fallback=True,
            top_n=3
        )
        self.assertTrue(len(blocks) > 0)
        self.assertTrue(blocks[0].is_split)
        self.assertIn("Split Group", blocks[0].reason)


if __name__ == "__main__":
    unittest.main()
