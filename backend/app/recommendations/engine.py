"""
Recommendation Engine for CinePilot AI.
Synthesizes candidate shows and live seat intelligence into ranked multi-strategy recommendations.
"""

from typing import List, Dict, Optional, Any
from app.models.domain import (
    Showtime, SeatMap, ContiguousSeatBlock, ShowRecommendation,
    RecommendationStrategy
)
from app.seat_engine.engine import seat_engine
from app.recommendations.strategies import RecommendationStrategyEvaluator
from app.repositories.store import store


class RecommendationEngine:
    """Orchestrates candidate show evaluation and transparent recommendation ranking."""

    def __init__(self):
        self.evaluator = RecommendationStrategyEvaluator()

    def generate_recommendations(
        self,
        shows: List[Showtime],
        required_seats: int = 2,
        seat_position_preference: str = "centre",
        preferred_category: Optional[str] = None,
        max_budget_per_ticket: Optional[float] = None,
        preferred_time: Optional[str] = None,
        top_k: int = 4
    ) -> List[ShowRecommendation]:
        """
        Evaluates candidate shows with their respective seat maps and produces
        top multi-strategy recommendations with detailed explanations.
        """
        if not shows:
            return []

        # Analyze best seats for each show
        show_seat_pairs: List[Dict[str, Any]] = []

        for show in shows:
            seat_map = store.get_seat_map(show.id)
            best_block: Optional[ContiguousSeatBlock] = None

            if seat_map:
                candidate_blocks = seat_engine.find_best_seats(
                    seat_map=seat_map,
                    required_seats=required_seats,
                    position_preference=seat_position_preference,
                    preferred_category=preferred_category,
                    max_budget_per_ticket=max_budget_per_ticket,
                    top_n=1
                )
                if candidate_blocks:
                    best_block = candidate_blocks[0]

            show_seat_pairs.append({
                "show": show,
                "seat_block": best_block,
                "price": best_block.unit_price if best_block else show.min_price
            })

        recommendations: List[ShowRecommendation] = []

        # Strategy 1: BEST OVERALL
        best_overall_candidate = None
        highest_overall_score = -1.0
        best_overall_meta = None

        for item in show_seat_pairs:
            score, exp, high, trades = self.evaluator.evaluate_best_overall(
                show=item["show"],
                seat_block=item["seat_block"],
                required_seats=required_seats,
                target_time=preferred_time
            )
            if score > highest_overall_score:
                highest_overall_score = score
                best_overall_candidate = item
                best_overall_meta = (exp, high, trades)

        if best_overall_candidate and best_overall_meta:
            exp, high, trades = best_overall_meta
            unit_p = best_overall_candidate["price"]
            recommendations.append(ShowRecommendation(
                rank=1,
                strategy=RecommendationStrategy.BEST_OVERALL,
                show=best_overall_candidate["show"],
                best_seat_block=best_overall_candidate["seat_block"],
                total_cost=unit_p * required_seats,
                match_score=highest_overall_score,
                explanation=exp,
                highlights=high,
                trade_offs=trades
            ))

        # Strategy 2: CHEAPEST OPTION
        # Find candidate with lowest price that is different if possible
        sorted_by_price = sorted(show_seat_pairs, key=lambda x: x["price"])
        cheapest_candidate = sorted_by_price[0]
        c_score, c_exp, c_high, c_trades = self.evaluator.evaluate_cheapest(
            show=cheapest_candidate["show"],
            seat_block=cheapest_candidate["seat_block"],
            required_seats=required_seats
        )
        recommendations.append(ShowRecommendation(
            rank=2,
            strategy=RecommendationStrategy.CHEAPEST,
            show=cheapest_candidate["show"],
            best_seat_block=cheapest_candidate["seat_block"],
            total_cost=cheapest_candidate["price"] * required_seats,
            match_score=c_score,
            explanation=c_exp,
            highlights=c_high,
            trade_offs=c_trades
        ))

        # Strategy 3: BEST SEATS
        # Highest seat block score
        pairs_with_seats = [x for x in show_seat_pairs if x["seat_block"] is not None]
        if pairs_with_seats:
            sorted_by_seat_score = sorted(pairs_with_seats, key=lambda x: x["seat_block"].score, reverse=True)
            best_seat_candidate = sorted_by_seat_score[0]
            s_score, s_exp, s_high, s_trades = self.evaluator.evaluate_best_seats(
                show=best_seat_candidate["show"],
                seat_block=best_seat_candidate["seat_block"]
            )
            recommendations.append(ShowRecommendation(
                rank=3,
                strategy=RecommendationStrategy.BEST_SEATS,
                show=best_seat_candidate["show"],
                best_seat_block=best_seat_candidate["seat_block"],
                total_cost=best_seat_candidate["price"] * required_seats,
                match_score=s_score,
                explanation=s_exp,
                highlights=s_high,
                trade_offs=s_trades
            ))

        # Strategy 4: CLOSEST THEATRE or BEST FORMAT
        # Premium format candidate (IMAX / 4DX)
        premium_candidates = [
            x for x in show_seat_pairs
            if "IMAX" in x["show"].screen_format or "4DX" in x["show"].screen_format
        ]
        if premium_candidates:
            prem = premium_candidates[0]
            recommendations.append(ShowRecommendation(
                rank=4,
                strategy=RecommendationStrategy.BEST_FORMAT,
                show=prem["show"],
                best_seat_block=prem["seat_block"],
                total_cost=prem["price"] * required_seats,
                match_score=0.92,
                explanation=f"Ultimate premium cinema experience: {prem['show'].screen_format} projection and acoustics.",
                highlights=[f"Screen format: {prem['show'].screen_format}", f"Theatre: {prem['show'].theatre_name}"],
                trade_offs=[]
            ))
        else:
            closest_cand = sorted(show_seat_pairs, key=lambda x: x["show"].theatre_distance_km)[0]
            recommendations.append(ShowRecommendation(
                rank=4,
                strategy=RecommendationStrategy.CLOSEST_THEATRE,
                show=closest_cand["show"],
                best_seat_block=closest_cand["seat_block"],
                total_cost=closest_cand["price"] * required_seats,
                match_score=0.88,
                explanation=f"Nearest theatre: {closest_cand['show'].theatre_distance_km} km away from your location.",
                highlights=[f"{closest_cand['show'].theatre_distance_km} km distance"],
                trade_offs=[]
            ))

        return recommendations[:top_k]

    def build_comparison_matrix(self, shows: List[Showtime]) -> List[Dict[str, Any]]:
        """
        Produces a normalized cross-platform comparison table:
        theatre, platform, movie, showtime, format, min_price, max_price, distance, rating.
        """
        matrix = []
        for s in shows:
            matrix.append({
                "show_id": s.id,
                "theatre": s.theatre_name,
                "platform": s.provider.title(),
                "movie": s.movie_title,
                "showtime": s.start_time,
                "format": s.screen_format,
                "price_range": f"₹{s.min_price:0.0f} - ₹{s.max_price:0.0f}",
                "distance_km": f"{s.theatre_distance_km} km",
                "theatre_rating": f"{s.theatre_rating}★",
                "availability": s.availability_status
            })
        return matrix


# Singleton recommendation engine
recommendation_engine = RecommendationEngine()
