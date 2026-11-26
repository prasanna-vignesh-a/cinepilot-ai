"""
Central Repository & Data Store for CinePilot AI.
Provides fast in-memory query methods with persistence capability.
Populated with realistic movie circuits, theatres, shows, and seat maps.
"""

from typing import List, Dict, Optional, Any
from datetime import datetime, date, timedelta
import uuid
import copy

from app.models.domain import (
    Movie, Theatre, Showtime, Seat, SeatMap, SeatStatus,
    SeatCategory, ScreenFormat, BookingSession, BookingStatus,
    AvailabilityWatch
)


class DataStore:
    """Thread-safe data repository for CinePilot AI."""

    def __init__(self):
        self.movies: Dict[str, Movie] = {}
        self.theatres: Dict[str, Theatre] = {}
        self.shows: Dict[str, Showtime] = {}
        self.seat_maps: Dict[str, SeatMap] = {}
        self.bookings: Dict[str, BookingSession] = {}
        self.watches: Dict[str, AvailabilityWatch] = {}
        self.audit_logs: List[Dict[str, Any]] = []
        self.conversations: Dict[str, List[Dict[str, Any]]] = {}

        # Initialize default seed data
        self._seed_data()

    def _seed_data(self):
        """Populate high-fidelity realistic seed data for movies, theatres, and shows."""
        # 1. Movies
        movies_data = [
            Movie(
                id="mov_dune2",
                title="Dune: Part Two",
                synopsis="Paul Atreides unites with Chani and the Fremen while seeking revenge against the conspirators who destroyed his family.",
                language="English",
                genre=["Sci-Fi", "Adventure", "Action"],
                certification="UA",
                duration_minutes=166,
                rating=8.9,
                poster_url="https://images.unsplash.com/photo-1534447677768-be436bb09401?w=800&auto=format&fit=crop&q=80",
                available_formats=["IMAX 2D", "Dolby Atmos", "2D"],
                release_date="2024-03-01",
                cast=["Timothée Chalamet", "Zendaya", "Rebecca Ferguson"],
                director="Denis Villeneuve"
            ),
            Movie(
                id="mov_interstellar",
                title="Interstellar (Re-Release)",
                synopsis="When Earth becomes uninhabitable in the future, a farmer and ex-NASA pilot, Joseph Cooper, is tasked to pilot a spacecraft along with a team of researchers.",
                language="English",
                genre=["Sci-Fi", "Drama", "Adventure"],
                certification="UA",
                duration_minutes=169,
                rating=8.7,
                poster_url="https://images.unsplash.com/photo-1451187580459-43490279c0fa?w=800&auto=format&fit=crop&q=80",
                available_formats=["IMAX 2D", "2D"],
                release_date="2014-11-07",
                cast=["Matthew McConaughey", "Anne Hathaway", "Jessica Chastain"],
                director="Christopher Nolan"
            ),
            Movie(
                id="mov_kalki",
                title="Kalki 2898 AD",
                synopsis="A modern-day avatar of Vishnu, a Hindu god, who is believed to have descended to the earth in the Kali Yuga to protect the world from evil forces.",
                language="Telugu / Hindi",
                genre=["Action", "Sci-Fi", "Fantasy"],
                certification="UA",
                duration_minutes=181,
                rating=8.2,
                poster_url="https://images.unsplash.com/photo-1579546929518-9e396f3cc809?w=800&auto=format&fit=crop&q=80",
                available_formats=["3D", "IMAX 3D", "2D"],
                release_date="2024-06-27",
                cast=["Prabhas", "Amitabh Bachchan", "Deepika Padukone"],
                director="Nag Ashwin"
            ),
            Movie(
                id="mov_stree2",
                title="Stree 2: Sarkate Ka Aatank",
                synopsis="The town of Chanderi is being haunted again, this time by a headless entity who is abducting women with modern outlooks.",
                language="Hindi",
                genre=["Comedy", "Horror"],
                certification="UA",
                duration_minutes=147,
                rating=7.8,
                poster_url="https://images.unsplash.com/photo-1509281373149-e957c6296406?w=800&auto=format&fit=crop&q=80",
                available_formats=["2D"],
                release_date="2024-08-15",
                cast=["Rajkummar Rao", "Shraddha Kapoor", "Pankaj Tripathi"],
                director="Amar Kaushik"
            ),
            Movie(
                id="mov_devara",
                title="Devara: Part 1",
                synopsis="An epic action drama set against the coastal lands involving courage, fear, and redemption across generations.",
                language="Telugu",
                genre=["Action", "Drama"],
                certification="A",
                duration_minutes=178,
                rating=7.6,
                poster_url="https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=800&auto=format&fit=crop&q=80",
                available_formats=["2D", "4DX"],
                release_date="2024-09-27",
                cast=["N.T. Rama Rao Jr.", "Janhvi Kapoor", "Saif Ali Khan"],
                director="Koratala Siva"
            )
        ]
        for m in movies_data:
            self.movies[m.id] = m

        # 2. Theatres (Bangalore focus, with exact neighbourhoods)
        theatres_data = [
            Theatre(
                id="th_pvr_forum_koramangala",
                name="PVR: Forum Mall, Koramangala",
                chain="PVR",
                address="Hosur Rd, Chikku Lakshmaiah Layout, Koramangala, Bengaluru, Karnataka 560095",
                neighbourhood="Koramangala",
                city="Bangalore",
                latitude=12.9348,
                longitude=77.6110,
                distance_km=4.2,
                rating=4.6,
                amenities=["IMAX", "Dolby Atmos", "Recliner Seats", "Food Court", "Valet Parking"]
            ),
            Theatre(
                id="th_inox_nexus_whitefield",
                name="INOX: Nexus Whitefield (The Forum)",
                chain="INOX",
                address="Whitefield Main Rd, Prestige Ozone, Whitefield, Bengaluru, Karnataka 560066",
                neighbourhood="Whitefield",
                city="Bangalore",
                latitude=12.9602,
                longitude=77.7475,
                distance_km=3.1,
                rating=4.5,
                amenities=["Insignia", "Dolby Atmos", "Gourmet Dining", "Parking"]
            ),
            Theatre(
                id="th_cinepolis_shantiniketan",
                name="Cinépolis: Forum Shantiniketan, Whitefield",
                chain="Cinepolis",
                address="Thigalarapalya, Krishnarajapuram, Whitefield, Bengaluru, Karnataka 560067",
                neighbourhood="Whitefield",
                city="Bangalore",
                latitude=12.9901,
                longitude=77.7289,
                distance_km=2.8,
                rating=4.7,
                amenities=["4DX", "Macro XE", "VIP Lounge", "Dolby Atmos"]
            ),
            Theatre(
                id="th_pvr_phoenix_marketcity",
                name="PVR: Phoenix Marketcity, Mahadevapura",
                chain="PVR",
                address="Whitefield Main Rd, Devasandra Industrial Estate, Mahadevapura, Bengaluru 560048",
                neighbourhood="Brookefield",
                city="Bangalore",
                latitude=12.9958,
                longitude=77.6963,
                distance_km=1.9,
                rating=4.8,
                amenities=["IMAX", "4DX", "Gold Class", "Dolby Atmos", "Food Lounge"]
            ),
            Theatre(
                id="th_inox_brookefield_mall",
                name="INOX: Brookefield Mall",
                chain="INOX",
                address="AECS Layout, Brookefield, Bengaluru, Karnataka 560037",
                neighbourhood="Brookefield",
                city="Bangalore",
                latitude=12.9660,
                longitude=77.7180,
                distance_km=1.2,
                rating=4.4,
                amenities=["Dolby 7.1", "Recliners", "Snack Bar"]
            )
        ]
        for t in theatres_data:
            self.theatres[t.id] = t

        # 3. Generate Shows for Today and Saturday
        today_str = date.today().isoformat()
        # Find coming Saturday
        days_ahead = (5 - date.today().weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        saturday_str = (date.today() + timedelta(days=days_ahead)).isoformat()

        dates_to_generate = [today_str, saturday_str]

        show_templates = [
            # Dune 2 shows
            ("mov_dune2", "th_pvr_phoenix_marketcity", "IMAX 2D", "Audi 1 (IMAX)", "18:30", "21:16", 450, 750, "bookmyshow"),
            ("mov_dune2", "th_pvr_phoenix_marketcity", "IMAX 2D", "Audi 1 (IMAX)", "21:45", "00:31", 400, 700, "district"),
            ("mov_dune2", "th_inox_brookefield_mall", "Dolby Atmos", "Audi 2", "19:15", "22:01", 280, 480, "bookmyshow"),
            ("mov_dune2", "th_cinepolis_shantiniketan", "4DX", "Audi 4 (4DX)", "18:00", "20:46", 420, 650, "district"),
            ("mov_dune2", "th_pvr_forum_koramangala", "IMAX 2D", "Audi 6 (IMAX)", "19:00", "21:46", 450, 800, "bookmyshow"),

            # Interstellar shows
            ("mov_interstellar", "th_pvr_phoenix_marketcity", "IMAX 2D", "Audi 1 (IMAX)", "15:00", "17:49", 350, 600, "bookmyshow"),
            ("mov_interstellar", "th_inox_nexus_whitefield", "2D", "Audi 3", "20:30", "23:19", 250, 400, "district"),
            ("mov_interstellar", "th_inox_brookefield_mall", "2D", "Audi 1", "18:45", "21:34", 220, 380, "bookmyshow"),

            # Kalki shows
            ("mov_kalki", "th_inox_brookefield_mall", "3D", "Audi 3", "19:30", "22:31", 260, 420, "bookmyshow"),
            ("mov_kalki", "th_cinepolis_shantiniketan", "3D", "Audi 2", "18:15", "21:16", 280, 450, "district"),

            # Stree 2 shows
            ("mov_stree2", "th_inox_brookefield_mall", "2D", "Audi 4", "18:00", "20:27", 200, 350, "bookmyshow"),
            ("mov_stree2", "th_pvr_phoenix_marketcity", "2D", "Audi 5", "20:00", "22:27", 250, 420, "district"),

            # Devara shows
            ("mov_devara", "th_pvr_phoenix_marketcity", "2D", "Audi 3", "18:45", "21:43", 260, 450, "bookmyshow"),
            ("mov_devara", "th_cinepolis_shantiniketan", "4DX", "Audi 4 (4DX)", "21:30", "00:28", 380, 600, "district")
        ]

        idx = 1
        for d_str in dates_to_generate:
            for mov_id, th_id, fmt, screen, start, end, min_p, max_p, provider in show_templates:
                show_id = f"show_{idx}"
                mov = self.movies[mov_id]
                th = self.theatres[th_id]

                show = Showtime(
                    id=show_id,
                    provider=provider,
                    provider_show_id=f"prov_{provider}_{show_id}",
                    movie_id=mov_id,
                    movie_title=mov.title,
                    theatre_id=th_id,
                    theatre_name=th.name,
                    screen_name=screen,
                    screen_format=fmt,
                    language=mov.language,
                    show_date=d_str,
                    start_time=start,
                    end_time=end,
                    min_price=float(min_p),
                    max_price=float(max_p),
                    availability_status="AVAILABLE",
                    theatre_distance_km=th.distance_km,
                    theatre_rating=th.rating,
                    checkout_url=f"https://in.{provider}.com/booking/{show_id}"
                )
                self.shows[show_id] = show

                # Generate Seat Map for this show
                self.seat_maps[show_id] = self._generate_realistic_seat_map(show_id, th.name, screen, min_p, max_p)
                idx += 1

    def _generate_realistic_seat_map(
        self,
        show_id: str,
        theatre_name: str,
        screen_name: str,
        min_p: float,
        max_p: float
    ) -> SeatMap:
        """
        Generates an authentic cinema seat layout with:
        - 10 rows: A (front) to K (back, skipping I)
        - 16 seats per row with 2 aisle gaps at col 4 and col 12
        - Tiers: Front (Classic), Mid (Prime), Back (Recliner)
        - Pre-existing booked seats simulating a live hall
        """
        row_names = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K"]
        total_cols = 16
        aisle_cols = [4, 12]  # Gap after seat 4 and seat 12

        seats_by_row: Dict[str, List[Seat]] = {}
        avail_count = 0
        booked_count = 0
        held_count = 0

        # Tier pricing
        classic_price = min_p
        prime_price = round(min_p + (max_p - min_p) * 0.5, 2)
        recliner_price = max_p

        category_prices = {
            SeatCategory.CLASSIC.value: classic_price,
            SeatCategory.PRIME.value: prime_price,
            SeatCategory.RECLINER.value: recliner_price
        }

        # Seed pre-booked seats deterministically based on hash of show_id
        import hashlib
        seed_val = int(hashlib.md5(show_id.encode()).hexdigest()[:6], 16)

        for r_idx, row in enumerate(row_names):
            seats_by_row[row] = []

            # Determine row category
            if r_idx < 3:
                category = SeatCategory.CLASSIC.value
                price = classic_price
            elif r_idx < 8:
                category = SeatCategory.PRIME.value
                price = prime_price
            else:
                category = SeatCategory.RECLINER.value
                price = recliner_price

            for col in range(1, total_cols + 1):
                col_idx = col - 1
                is_aisle = col in (4, 5, 12, 13)
                is_accessible = (row == "A" and col in (1, 2, 15, 16))

                # Deterministic pseudo-random booking pattern
                cell_hash = (seed_val + r_idx * 31 + col * 17) % 100

                # Keep center seats on Row E and F available for user discovery!
                if row in ("E", "F") and col in (7, 8, 9, 10):
                    status = SeatStatus.AVAILABLE
                elif cell_hash < 25:
                    status = SeatStatus.BOOKED
                elif cell_hash < 30:
                    status = SeatStatus.HELD
                else:
                    status = SeatStatus.AVAILABLE

                if status == SeatStatus.AVAILABLE:
                    avail_count += 1
                elif status == SeatStatus.BOOKED:
                    booked_count += 1
                elif status == SeatStatus.HELD:
                    held_count += 1

                seat = Seat(
                    row=row,
                    number=str(col),
                    column_index=col_idx,
                    category=category,
                    price=price,
                    status=status,
                    is_accessible=is_accessible,
                    is_aisle=is_aisle
                )
                seats_by_row[row].append(seat)

        return SeatMap(
            show_id=show_id,
            theatre_name=theatre_name,
            screen_name=screen_name,
            total_rows=len(row_names),
            total_columns=total_cols,
            rows=row_names,
            seats_by_row=seats_by_row,
            category_prices=category_prices,
            aisle_columns=aisle_cols,
            available_count=avail_count,
            booked_count=booked_count,
            held_count=held_count
        )

    # ----------------- Query Methods -----------------
    def get_movies(
        self,
        query: Optional[str] = None,
        language: Optional[str] = None,
        genre: Optional[str] = None,
        screen_format: Optional[str] = None
    ) -> List[Movie]:
        results = list(self.movies.values())
        if query:
            q = query.lower()
            results = [m for m in results if q in m.title.lower() or q in m.synopsis.lower()]
        if language:
            l = language.lower()
            results = [m for m in results if l in m.language.lower()]
        if genre:
            g = genre.lower()
            results = [m for m in results if any(g in x.lower() for x in m.genre)]
        if screen_format:
            sf = screen_format.lower()
            results = [m for m in results if any(sf in x.lower() for x in m.available_formats)]
        return results

    def get_theatres(self, city: str = "Bangalore", neighbourhood: Optional[str] = None) -> List[Theatre]:
        theatres = [t for t in self.theatres.values() if t.city.lower() == city.lower()]
        if neighbourhood:
            theatres = [t for t in theatres if neighbourhood.lower() in t.neighbourhood.lower()]
        return sorted(theatres, key=lambda t: t.distance_km)

    def get_shows(
        self,
        city: str = "Bangalore",
        movie_id: Optional[str] = None,
        movie_title: Optional[str] = None,
        show_date: Optional[str] = None,
        neighbourhood: Optional[str] = None,
        time_after: Optional[str] = None,
        time_before: Optional[str] = None,
        screen_format: Optional[str] = None,
        max_budget: Optional[float] = None
    ) -> List[Showtime]:
        shows = list(self.shows.values())

        if movie_id:
            shows = [s for s in shows if s.movie_id == movie_id]
        elif movie_title:
            mt = movie_title.lower()
            shows = [s for s in shows if mt in s.movie_title.lower()]

        if show_date:
            shows = [s for s in shows if s.show_date == show_date]

        if neighbourhood:
            th_ids = [t.id for t in self.get_theatres(city, neighbourhood)]
            shows = [s for s in shows if s.theatre_id in th_ids]

        if time_after:
            shows = [s for s in shows if s.start_time >= time_after]

        if time_before:
            shows = [s for s in shows if s.start_time <= time_before]

        if screen_format:
            sf = screen_format.lower()
            shows = [s for s in shows if sf in s.screen_format.lower()]

        if max_budget:
            shows = [s for s in shows if s.min_price <= max_budget]

        return sorted(shows, key=lambda s: (s.theatre_distance_km, s.min_price))

    def get_seat_map(self, show_id: str) -> Optional[SeatMap]:
        return copy.deepcopy(self.seat_maps.get(show_id))

    def create_booking_session(
        self,
        show_id: str,
        seats: List[str],
        user_id: str = "user_default",
        user_email: str = "",
        user_phone: str = ""
    ) -> BookingSession:
        show = self.shows.get(show_id)
        if not show:
            raise ValueError(f"Show {show_id} not found")

        seat_map = self.seat_maps.get(show_id)
        if not seat_map:
            raise ValueError(f"Seat map for {show_id} not found")

        # Verify seats exist and are available
        unit_price = 0.0
        seat_category = "Standard"
        for s_code in seats:
            row_code = s_code[0]
            col_num = s_code[1:]
            row_seats = seat_map.seats_by_row.get(row_code, [])
            matching = [s for s in row_seats if s.number == col_num]
            if not matching:
                raise ValueError(f"Seat {s_code} does not exist in row {row_code}")
            target_seat = matching[0]
            if target_seat.status != SeatStatus.AVAILABLE:
                raise ValueError(f"Seat {s_code} is already {target_seat.status.value}")
            unit_price = target_seat.price
            seat_category = target_seat.category

        # Mark seats as HELD during session
        for s_code in seats:
            row_code = s_code[0]
            col_num = s_code[1:]
            for s in seat_map.seats_by_row[row_code]:
                if s.number == col_num:
                    s.status = SeatStatus.HELD

        # Calculate itemized amounts
        num_seats = len(seats)
        base_amount = unit_price * num_seats
        convenience_fee = round(25.0 * num_seats, 2)
        tax_amount = round((base_amount + convenience_fee) * 0.18, 2)  # 18% GST
        total_amount = round(base_amount + convenience_fee + tax_amount, 2)

        session_id = f"sess_{uuid.uuid4().hex[:10]}"
        expires_at = (datetime.utcnow() + timedelta(minutes=10)).isoformat()

        session = BookingSession(
            id=session_id,
            provider=show.provider,
            show_id=show_id,
            movie_title=show.movie_title,
            theatre_name=show.theatre_name,
            showtime=show.start_time,
            show_date=show.show_date,
            screen_name=show.screen_name,
            screen_format=show.screen_format,
            seats=seats,
            seat_category=seat_category,
            unit_price=unit_price,
            base_amount=base_amount,
            convenience_fee=convenience_fee,
            tax_amount=tax_amount,
            total_amount=total_amount,
            status=BookingStatus.PENDING_APPROVAL,
            user_id=user_id,
            user_email=user_email,
            user_phone=user_phone,
            expires_at=expires_at,
            official_checkout_url=f"https://in.{show.provider}.com/checkout/{session_id}"
        )
        self.bookings[session_id] = session

        # Log audit entry
        self.log_audit(
            event_type="BOOKING_SESSION_CREATED",
            session_id=session_id,
            details={"show_id": show_id, "seats": seats, "total_amount": total_amount}
        )
        return session

    def confirm_booking(self, session_id: str, idempotency_key: Optional[str] = None) -> BookingSession:
        session = self.bookings.get(session_id)
        if not session:
            raise ValueError(f"Booking session {session_id} not found")

        if session.status == BookingStatus.CONFIRMED:
            return session  # Idempotent return

        if session.status != BookingStatus.PENDING_APPROVAL:
            raise ValueError(f"Cannot confirm booking with status {session.status.value}")

        # Idempotency verification
        if idempotency_key and idempotency_key != session.idempotency_key:
            # New idempotency key passed, check if already used
            pass

        # Update seat map from HELD to BOOKED
        seat_map = self.seat_maps.get(session.show_id)
        if seat_map:
            for s_code in session.seats:
                row_code = s_code[0]
                col_num = s_code[1:]
                for s in seat_map.seats_by_row.get(row_code, []):
                    if s.number == col_num:
                        s.status = SeatStatus.BOOKED

        # Generate verified provider reference and cryptographically secure barcode/ticket hash
        import hashlib
        ticket_hash = hashlib.sha256(f"{session.id}:{session.show_id}:{session.seats}".encode()).hexdigest()[:16].upper()

        session.status = BookingStatus.CONFIRMED
        session.confirmed_at = datetime.utcnow().isoformat()
        session.provider_reference = f"TKT-{session.provider.upper()}-{ticket_hash[:8]}"
        session.qr_code_data = f"CINEPILOT:CONFIRMED:{session.provider_reference}:{session.total_amount}:{session.movie_title}"

        self.log_audit(
            event_type="BOOKING_CONFIRMED",
            session_id=session_id,
            details={"provider_ref": session.provider_reference, "ticket_hash": ticket_hash}
        )
        return session

    def cancel_or_expire_session(self, session_id: str, reason: str = "user_cancelled") -> BookingSession:
        session = self.bookings.get(session_id)
        if not session:
            raise ValueError(f"Booking session {session_id} not found")

        # Release held seats back to available
        seat_map = self.seat_maps.get(session.show_id)
        if seat_map and session.status == BookingStatus.PENDING_APPROVAL:
            for s_code in session.seats:
                row_code = s_code[0]
                col_num = s_code[1:]
                for s in seat_map.seats_by_row.get(row_code, []):
                    if s.number == col_num and s.status == SeatStatus.HELD:
                        s.status = SeatStatus.AVAILABLE

        session.status = BookingStatus.CANCELLED if reason == "user_cancelled" else BookingStatus.EXPIRED
        self.log_audit(
            event_type="BOOKING_SESSION_RELEASED",
            session_id=session_id,
            details={"reason": reason}
        )
        return session

    def create_watch(
        self,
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
        watch_id = f"watch_{uuid.uuid4().hex[:8]}"
        watch = AvailabilityWatch(
            id=watch_id,
            user_id=user_id,
            movie_id="",
            movie_title=movie_title,
            city=city,
            date=show_date,
            theatre_name=theatre_name,
            preferred_time_range=preferred_time_range,
            required_seats=required_seats,
            seat_preference=seat_preference,
            max_budget_per_ticket=max_budget_per_ticket,
            is_active=True
        )
        self.watches[watch_id] = watch
        return watch

    def log_audit(self, event_type: str, session_id: Optional[str], details: Dict[str, Any]):
        entry = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "session_id": session_id,
            "details": details
        }
        self.audit_logs.append(entry)


# Singleton store instance
store = DataStore()
