"""
Unit Tests for Recommendation Engine and Strategy Rankings.
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.repositories.store import store
from app.recommendations.engine import recommendation_engine
from app.models.domain import RecommendationStrategy


class TestRecommendationEngine(unittest.TestCase):

    def test_multi_strategy_recommendations(self):
        """Verify that multi-strategy recommendations are generated with distinct strategies."""
        shows = store.get_shows(city="Bangalore", movie_title="Dune")
        self.assertTrue(len(shows) > 0)

        recs = recommendation_engine.generate_recommendations(
            shows=shows,
            required_seats=3,
            seat_position_preference="centre",
            top_k=4
        )
        self.assertTrue(len(recs) >= 2)

        strategies = [r.strategy for r in recs]
        self.assertIn(RecommendationStrategy.BEST_OVERALL, strategies)
        self.assertIn(RecommendationStrategy.CHEAPEST, strategies)

        # Verify explanations and highlights are populated
        for r in recs:
            self.assertTrue(r.explanation)
            self.assertTrue(len(r.highlights) > 0)
            self.assertGreater(r.total_cost, 0)


if __name__ == "__main__":
    unittest.main()
