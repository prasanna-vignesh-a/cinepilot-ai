"""
Availability Watcher & Notification Service for CinePilot AI.
Monitors shows and alerts users when matching seats become available.
"""

from typing import List, Dict, Optional, Any
from app.repositories.store import store
from app.models.domain import AvailabilityWatch
from app.seat_engine.engine import seat_engine


class WatchService:
    """Service for monitoring cinema seat availability."""

    @staticmethod
    def create_watch(
        movie_title: str,
        city: str,
        show_date: str,
        theatre_name: Optional[str] = None,
        preferred_time_range: Optional[str] = None,
        required_seats: int = 2,
        seat_preference: str = "centre",
        max_budget_per_ticket: Optional[float] = None,
        user_id: str = "user_default"
    ) -> AvailabilityWatch:
        return store.create_watch(
            movie_title=movie_title,
            city=city,
            show_date=show_date,
            theatre_name=theatre_name,
            preferred_time_range=preferred_time_range,
            required_seats=required_seats,
            seat_preference=seat_preference,
            max_budget_per_ticket=max_budget_per_ticket,
            user_id=user_id
        )

    @staticmethod
    def list_watches(user_id: str = "user_default") -> List[AvailabilityWatch]:
        return [w for w in store.watches.values() if w.user_id == user_id and w.is_active]

    @staticmethod
    def delete_watch(watch_id: str) -> bool:
        if watch_id in store.watches:
            store.watches[watch_id].is_active = False
            return True
        return False

    @staticmethod
    def evaluate_active_watches() -> List[Dict[str, Any]]:
        """
        Polls active watches against current seat maps without excessive requests.
        Returns triggered alerts.
        """
        notifications: List[Dict[str, Any]] = []
        for watch in list(store.watches.values()):
            if not watch.is_active or watch.notified:
                continue

            # Find matching shows
            matching_shows = store.get_shows(
                city=watch.city,
                movie_title=watch.movie_title,
                show_date=watch.date,
                max_budget=watch.max_budget_per_ticket
            )

            for show in matching_shows:
                seat_map = store.get_seat_map(show.id)
                if not seat_map:
                    continue

                blocks = seat_engine.find_best_seats(
                    seat_map=seat_map,
                    required_seats=watch.required_seats,
                    position_preference=watch.seat_preference,
                    max_budget_per_ticket=watch.max_budget_per_ticket,
                    top_n=1
                )

                if blocks:
                    top_b = blocks[0]
                    watch.notified = True
                    alert = {
                        "watch_id": watch.id,
                        "movie_title": watch.movie_title,
                        "theatre_name": show.theatre_name,
                        "showtime": show.start_time,
                        "show_date": show.show_date,
                        "seats_found": f"Row {top_b.row} ({', '.join(top_b.seats)})",
                        "price_per_ticket": top_b.unit_price,
                        "message": f"Matching seats found! Row {top_b.row} ({', '.join(top_b.seats)}) is available for {show.movie_title} at {show.theatre_name}."
                    }
                    notifications.append(alert)
                    break

        return notifications


watch_service = WatchService()
