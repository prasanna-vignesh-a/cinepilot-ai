"""
Seat Intelligence Engine for CinePilot AI.
Detects contiguous seats, handles aisle boundaries, applies multi-criteria 2D scoring,
and generates split group seating fallbacks.
"""

from typing import List, Dict, Optional, Tuple
from app.models.domain import (
    SeatMap, Seat, SeatStatus, ContiguousSeatBlock
)
from app.seat_engine.scoring import SeatScoringModel


class SeatIntelligenceEngine:
    """Standalone deterministic seat analysis and recommendation engine."""

    def __init__(self, scoring_model: Optional[SeatScoringModel] = None):
        self.scoring = scoring_model or SeatScoringModel()

    def find_best_seats(
        self,
        seat_map: SeatMap,
        required_seats: int = 2,
        position_preference: str = "centre",
        preferred_category: Optional[str] = None,
        max_budget_per_ticket: Optional[float] = None,
        accessibility_required: bool = False,
        allow_split_fallback: bool = True,
        top_n: int = 5
    ) -> List[ContiguousSeatBlock]:
        """
        Analyzes the seat map and returns the top N ranked contiguous seat blocks.
        Falls back to split seating combinations if contiguous blocks are not available.
        """
        if required_seats <= 0:
            return []

        candidate_blocks: List[ContiguousSeatBlock] = []

        # 1. Search for contiguous blocks within each row
        for row_idx, row_name in enumerate(seat_map.rows):
            row_seats = seat_map.seats_by_row.get(row_name, [])
            if not row_seats:
                continue

            blocks_in_row = self._find_contiguous_in_row(
                row_seats=row_seats,
                row_idx=row_idx,
                row_name=row_name,
                total_rows=seat_map.total_rows,
                total_cols=seat_map.total_columns,
                required_seats=required_seats,
                aisle_columns=seat_map.aisle_columns,
                position_preference=position_preference,
                preferred_category=preferred_category,
                max_budget_per_ticket=max_budget_per_ticket,
                accessibility_required=accessibility_required
            )
            candidate_blocks.extend(blocks_in_row)

        # 2. If no contiguous block was found and group size >= 3, attempt split seating
        if not candidate_blocks and allow_split_fallback and required_seats >= 3:
            candidate_blocks = self._find_split_group_blocks(
                seat_map=seat_map,
                required_seats=required_seats,
                position_preference=position_preference,
                preferred_category=preferred_category,
                max_budget_per_ticket=max_budget_per_ticket
            )

        # Sort candidate blocks by score descending
        candidate_blocks.sort(key=lambda b: b.score, reverse=True)
        return candidate_blocks[:top_n]

    def _find_contiguous_in_row(
        self,
        row_seats: List[Seat],
        row_idx: int,
        row_name: str,
        total_rows: int,
        total_cols: int,
        required_seats: int,
        aisle_columns: List[int],
        position_preference: str,
        preferred_category: Optional[str],
        max_budget_per_ticket: Optional[float],
        accessibility_required: bool
    ) -> List[ContiguousSeatBlock]:
        """Finds all valid contiguous blocks of size `required_seats` in a given row."""
        blocks: List[ContiguousSeatBlock] = []
        n_seats = len(row_seats)

        if n_seats < required_seats:
            return []

        # Sliding window of size `required_seats`
        for i in range(n_seats - required_seats + 1):
            window = row_seats[i : i + required_seats]

            # 1. Check all seats in window are available
            if not all(s.status == SeatStatus.AVAILABLE for s in window):
                continue

            # 2. Check accessibility requirement
            if accessibility_required and not any(s.is_accessible for s in window):
                continue

            # 3. Check for aisle crossing:
            # Physical column indices must be consecutive without spanning an aisle
            col_indices = [s.column_index for s in window]
            is_contiguous_physical = True
            for k in range(len(col_indices) - 1):
                col_curr = col_indices[k]
                col_next = col_indices[k + 1]
                # If there is a missing column index or an aisle column between them, not contiguous
                if col_next != col_curr + 1:
                    is_contiguous_physical = False
                    break
                # If col_curr is in aisle_columns, then the gap is between col_curr and col_next
                if (col_curr + 1) in aisle_columns:
                    is_contiguous_physical = False
                    break

            if not is_contiguous_physical:
                continue

            # 4. Check category filter if preferred
            category = window[0].category
            unit_price = window[0].price
            total_price = sum(s.price for s in window)

            # Compute score
            score = self.scoring.compute_block_score(
                row_idx=row_idx,
                total_rows=total_rows,
                col_indices=col_indices,
                total_cols=total_cols,
                category=category,
                unit_price=unit_price,
                position_preference=position_preference,
                preferred_category=preferred_category,
                max_budget_per_ticket=max_budget_per_ticket,
                is_split=False
            )

            # Generate natural explanation
            reason = self._generate_explanation(
                row_name=row_name,
                seat_numbers=[s.number for s in window],
                col_indices=col_indices,
                total_cols=total_cols,
                row_idx=row_idx,
                total_rows=total_rows,
                category=category,
                unit_price=unit_price,
                score=score
            )

            block = ContiguousSeatBlock(
                row=row_name,
                seats=[s.number for s in window],
                seat_ids=[s.seat_id for s in window],
                column_indices=col_indices,
                category=category,
                unit_price=unit_price,
                total_price=total_price,
                score=score,
                reason=reason,
                is_split=False
            )
            blocks.append(block)

        return blocks

    def _find_split_group_blocks(
        self,
        seat_map: SeatMap,
        required_seats: int,
        position_preference: str,
        preferred_category: Optional[str],
        max_budget_per_ticket: Optional[float]
    ) -> List[ContiguousSeatBlock]:
        """
        When a full group cannot sit in one contiguous block, find the best
        split combination (e.g., 2 + 2, or 2 + 1) in close proximity.
        """
        split_blocks: List[ContiguousSeatBlock] = []
        half1 = required_seats // 2
        half2 = required_seats - half1

        # Search for sub-blocks of size half1 and half2
        for r_idx, row in enumerate(seat_map.rows):
            row_seats = seat_map.seats_by_row.get(row, [])
            sub_blocks1 = self._find_contiguous_in_row(
                row_seats=row_seats,
                row_idx=r_idx,
                row_name=row,
                total_rows=seat_map.total_rows,
                total_cols=seat_map.total_columns,
                required_seats=half1,
                aisle_columns=seat_map.aisle_columns,
                position_preference=position_preference,
                preferred_category=preferred_category,
                max_budget_per_ticket=max_budget_per_ticket,
                accessibility_required=False
            )
            if not sub_blocks1:
                continue

            # Look for half2 in the same row or adjacent row
            for adj_offset in [0, 1, -1]:
                target_r_idx = r_idx + adj_offset
                if target_r_idx < 0 or target_r_idx >= len(seat_map.rows):
                    continue
                target_row_name = seat_map.rows[target_r_idx]
                target_seats = seat_map.seats_by_row.get(target_row_name, [])

                sub_blocks2 = self._find_contiguous_in_row(
                    row_seats=target_seats,
                    row_idx=target_r_idx,
                    row_name=target_row_name,
                    total_rows=seat_map.total_rows,
                    total_cols=seat_map.total_columns,
                    required_seats=half2,
                    aisle_columns=seat_map.aisle_columns,
                    position_preference=position_preference,
                    preferred_category=preferred_category,
                    max_budget_per_ticket=max_budget_per_ticket,
                    accessibility_required=False
                )

                for b1 in sub_blocks1:
                    for b2 in sub_blocks2:
                        # Ensure no seat overlap if in same row
                        if b1.row == b2.row and set(b1.seats).intersection(set(b2.seats)):
                            continue

                        combined_seats = b1.seats + b2.seats
                        combined_ids = b1.seat_ids + b2.seat_ids
                        avg_score = round((b1.score + b2.score) * 0.42, 3)  # split penalty

                        split_desc = (
                            f"Split Group: {len(b1.seats)} in Row {b1.row} ({', '.join(b1.seats)}) & "
                            f"{len(b2.seats)} in Row {b2.row} ({', '.join(b2.seats)})"
                        )

                        combined_block = ContiguousSeatBlock(
                            row=f"{b1.row}/{b2.row}",
                            seats=combined_seats,
                            seat_ids=combined_ids,
                            column_indices=b1.column_indices + b2.column_indices,
                            category=f"{b1.category} / {b2.category}",
                            unit_price=b1.unit_price,
                            total_price=b1.total_price + b2.total_price,
                            score=avg_score,
                            reason=f"Near-contiguous split option. {split_desc}",
                            is_split=True,
                            split_note=split_desc
                        )
                        split_blocks.append(combined_block)

        split_blocks.sort(key=lambda b: b.score, reverse=True)
        return split_blocks[:3]

    def _generate_explanation(
        self,
        row_name: str,
        seat_numbers: List[str],
        col_indices: List[int],
        total_cols: int,
        row_idx: int,
        total_rows: int,
        category: str,
        unit_price: float,
        score: float
    ) -> str:
        """Constructs concise, evidence-based explanations of the seat quality."""
        midpoint = sum(col_indices) / len(col_indices)
        center_col = (total_cols - 1) / 2.0
        dist_from_center = abs(midpoint - center_col)

        if dist_from_center <= 1.5:
            h_desc = "Centrally aligned with screen center"
        elif dist_from_center <= 3.5:
            h_desc = "Near center with excellent viewing angle"
        else:
            h_desc = "Off-center angle"

        depth_ratio = row_idx / max(1, total_rows - 1)
        if depth_ratio > 0.75:
            v_desc = "back rows (elevated viewing)"
        elif depth_ratio >= 0.50:
            v_desc = "slightly behind the middle (theatre sweet spot)"
        elif depth_ratio >= 0.30:
            v_desc = "front-middle section"
        else:
            v_desc = "front rows near the screen"

        seats_str = ", ".join(seat_numbers)
        return (
            f"Row {row_name} (Seats {seats_str}): {h_desc}, located in {v_desc}. "
            f"{category} tier at ₹{unit_price:0.0f}/ticket. Quality score: {score * 100:0.0f}%."
        )


# Singleton seat engine
seat_engine = SeatIntelligenceEngine()
