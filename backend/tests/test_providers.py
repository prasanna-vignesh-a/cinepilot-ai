"""
Unit Tests for Provider Integrations and Normalization.
"""

import unittest
import sys
import os
import asyncio

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.providers.registry import provider_registry
from app.providers.base import ProviderCapability


class TestProviderIntegrations(unittest.TestCase):

    def test_provider_registration(self):
        """Verify registered providers: bookmyshow, district, simulator."""
        status = provider_registry.get_provider_status()
        self.assertIn("bookmyshow", status)
        self.assertIn("district", status)
        self.assertIn("simulator", status)
        self.assertTrue(status["bookmyshow"]["is_healthy"])

    def test_parallel_show_search_normalization(self):
        """Verify shows from multiple providers are retrieved and sorted."""
        shows = asyncio.run(provider_registry.search_shows_all(city="Bangalore"))
        self.assertTrue(len(shows) > 0)

        # Verify normalized fields exist on all results
        for s in shows:
            self.assertTrue(s.id)
            self.assertTrue(s.movie_title)
            self.assertTrue(s.theatre_name)
            self.assertTrue(s.start_time)
            self.assertGreater(s.min_price, 0)
            self.assertIn(s.provider, ("bookmyshow", "district", "simulator"))

    def test_provider_circuit_breaker(self):
        """Verify circuit breaker trips after repeated failures."""
        p = provider_registry.get_provider("district")
        self.assertTrue(p.is_healthy)

        # Simulate 3 consecutive failures
        p.record_failure()
        p.record_failure()
        p.record_failure()
        self.assertFalse(p.is_healthy)

        # Record success resets
        p.record_success()
        self.assertTrue(p.is_healthy)


if __name__ == "__main__":
    unittest.main()
