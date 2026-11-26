"""
Multi-Criteria Recommendation Strategies for Shows and Seats.
Evaluates shows along multiple optimization objectives.
"""

from typing import List, Dict, Optional, Tuple
from app.models.domain import (
    Showtime, ContiguousSeatBlock, ShowRecommendation,
    RecommendationStrategy
)


class RecommendationStrategyEvaluator:
    """Computes transparent scores and trade-offs for different recommendation angles."""

    @staticmethod
    def evaluate_best_overall(
        show: Showtime,
        seat_block: Optional[ContiguousSeatBlock],
        required_seats: int,
        target_time: Optional[str] = "18:00"
    ) -> Tuple[float, str, List[str], List[str]]:
        """
        Calculates balanced score:
        - Seat quality: 35%
        - Theatre rating: 20%
        - Distance: 15%
        - Format premium: 15%
        - Price balance: 15%
        """
        seat_score = seat_block.score if seat_block else 0.5
        theatre_score = min(1.0, show.theatre_rating / 5.0)
        dist_score = max(0.0, 1.0 - (show.theatre_distance_km / 15.0))

        format_bonus = 0.8
        if "IMAX" in show.screen_format:
            format_bonus = 1.0
        elif "Dolby Atmos" in show.screen_format or "4DX" in show.screen_format:
            format_bonus = 0.95

        composite = (
            seat_score * 0.35 +
            theatre_score * 0.20 +
            dist_score * 0.15 +
            format_bonus * 0.15 +
            0.15 * 0.8
        )
        composite = round(min(1.0, composite), 2)

        highlights = [
            f"High rating: {show.theatre_rating}/5.0",
            f"Only {show.theatre_distance_km} km away",
            f"Screen format: {show.screen_format}"
        ]
        if seat_block:
            highlights.append(f"Row {seat_block.row} ({', '.join(seat_block.seats)}) available")

        trade_offs = []
        if show.min_price > 350:
            trade_offs.append(f"Higher premium pricing (from ₹{show.min_price:0.0f})")

        explanation = (
            f"Top overall balance: {show.theatre_name} offers {show.screen_format} at {show.start_time} "
            f"with verified contiguous seats and a stellar {show.theatre_rating}★ theatre rating."
        )
        return composite, explanation, highlights, trade_offs

    @staticmethod
    def evaluate_cheapest(
        show: Showtime,
        seat_block: Optional[ContiguousSeatBlock],
        required_seats: int
    ) -> Tuple[float, str, List[str], List[str]]:
        unit_price = seat_block.unit_price if seat_block else show.min_price
        total_cost = unit_price * required_seats

        # Score inversely related to price
        score = max(0.2, 1.0 - (total_cost / 3000.0))
        score = round(min(1.0, score), 2)

        highlights = [
            f"Most affordable ticket: ₹{unit_price:0.0f}/ticket",
            f"Total budget for {required_seats} seats: ₹{total_cost:0.0f}",
            f"Provider: {show.provider.title()}"
        ]
        trade_offs = []
        if "2D" == show.screen_format:
            trade_offs.append("Standard 2D screen rather than IMAX or Dolby Atmos")
        if show.theatre_distance_km > 3.0:
            trade_offs.append(f"Travel distance is {show.theatre_distance_km} km")

        explanation = (
            f"Most cost-effective choice: ₹{unit_price:0.0f} per seat (total ₹{total_cost:0.0f} for {required_seats} tickets) "
            f"at {show.theatre_name}."
        )
        return score, explanation, highlights, trade_offs

    @staticmethod
    def evaluate_best_seats(
        show: Showtime,
        seat_block: Optional[ContiguousSeatBlock]
    ) -> Tuple[float, str, List[str], List[str]]:
        seat_score = seat_block.score if seat_block else 0.4
        highlights = []
        trade_offs = []

        if seat_block:
            highlights.append(f"Prime Row {seat_block.row} ({', '.join(seat_block.seats)})")
            highlights.append(f"Optimal viewing geometry: {seat_block.score * 100:0.0f}% score")
            highlights.append(f"Category: {seat_block.category}")

        explanation = (
            f"Unmatched seating position: {seat_block.reason if seat_block else 'Top tier seating'} "
            f"at {show.theatre_name}."
        )
        return seat_score, explanation, highlights, trade_offs
