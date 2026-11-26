"""
Mathematical Scoring Models for Cinema Seat Intelligence.
Implements deterministic 2D geometric and preference scoring functions.
"""

import math
from typing import Dict, List, Optional
from app.models.domain import Seat, SeatStatus, SeatCategory


class SeatScoringModel:
    """Deterministic geometric and preference scoring calculations."""

    @staticmethod
    def calculate_horizontal_score(col_indices: List[int], total_cols: int) -> float:
        """
        Calculates how close a seat block is to the horizontal center of the screen.
        Returns a score in [0.0, 1.0], where 1.0 is dead-center.
        """
        if not col_indices or total_cols <= 1:
            return 0.5

        block_midpoint = sum(col_indices) / len(col_indices)
        screen_center = (total_cols - 1) / 2.0
        max_dist = max(screen_center, (total_cols - 1) - screen_center)

        dist = abs(block_midpoint - screen_center)
        score = 1.0 - (dist / max_dist)
        return max(0.0, min(1.0, score))

    @staticmethod
    def calculate_vertical_score(
        row_idx: int,
        total_rows: int,
        preference: str = "centre"
    ) -> float:
        """
        Calculates how closely the row matches the user's vertical viewing preference.
        Rows: 0 (front row nearest screen) to total_rows - 1 (back row).

        Preferences:
        - "centre" (default): Ideal sweet spot is slightly behind middle (~65% depth from screen).
        - "back": Ideal depth is 90% (near back/top).
        - "front": Ideal depth is 20% (close to screen).
        - "any": Uniformly flat score with slight bias towards mid-back.
        """
        if total_rows <= 1:
            return 1.0

        depth_ratio = row_idx / (total_rows - 1)  # 0.0 (front) to 1.0 (back)

        if preference == "front":
            ideal_depth = 0.25
            sigma = 0.25
        elif preference == "back":
            ideal_depth = 0.90
            sigma = 0.25
        elif preference == "any":
            ideal_depth = 0.60
            sigma = 0.50
        else:
            # "centre" / "center" / default: slightly behind middle
            ideal_depth = 0.65
            sigma = 0.28

        # Gaussian falloff from ideal depth
        delta = depth_ratio - ideal_depth
        score = math.exp(-0.5 * (delta / sigma) ** 2)
        return max(0.0, min(1.0, score))

    @staticmethod
    def calculate_category_score(
        category: str,
        price: float,
        preferred_category: Optional[str] = None,
        max_budget_per_ticket: Optional[float] = None
    ) -> float:
        """
        Evaluates category fit and budget compliance.
        """
        score = 0.8  # baseline

        if preferred_category:
            if preferred_category.lower() in category.lower():
                score += 0.2
            else:
                score -= 0.1

        if max_budget_per_ticket and max_budget_per_ticket > 0:
            if price <= max_budget_per_ticket:
                # Bonus for being comfortably within budget
                savings_ratio = (max_budget_per_ticket - price) / max_budget_per_ticket
                score += min(0.15, savings_ratio * 0.15)
            else:
                # Penalty for exceeding budget
                overage_ratio = (price - max_budget_per_ticket) / max_budget_per_ticket
                score -= min(0.5, overage_ratio * 0.5)

        return max(0.1, min(1.0, score))

    @classmethod
    def compute_block_score(
        cls,
        row_idx: int,
        total_rows: int,
        col_indices: List[int],
        total_cols: int,
        category: str,
        unit_price: float,
        position_preference: str = "centre",
        preferred_category: Optional[str] = None,
        max_budget_per_ticket: Optional[float] = None,
        is_split: bool = False
    ) -> float:
        """
        Weighted combination score in range [0.0, 1.0].
        Weights:
        - Horizontal Center: 40%
        - Vertical Viewing Depth: 35%
        - Category & Price Fit: 25%
        - Split penalty: -25%
        """
        h_score = cls.calculate_horizontal_score(col_indices, total_cols)
        v_score = cls.calculate_vertical_score(row_idx, total_rows, position_preference)
        c_score = cls.calculate_category_score(category, unit_price, preferred_category, max_budget_per_ticket)

        composite = (h_score * 0.40) + (v_score * 0.35) + (c_score * 0.25)
        if is_split:
            composite *= 0.75  # Split block penalty

        return round(max(0.0, min(1.0, composite)), 3)
