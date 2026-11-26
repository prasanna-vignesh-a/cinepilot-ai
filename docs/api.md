# CinePilot AI — REST API Reference

Base URL: `http://localhost:8000/api/v1`

---

## 1. System & Health

### `GET /health`
Returns the status of the backend, provider circuit-breaker health, and active watches.

**Response:**
```json
{
  "status": "ok",
  "version": "1.0.0",
  "providers": {
    "bookmyshow": true,
    "district": true,
    "simulator": true
  },
  "active_watches": 2
}
```

---

## 2. Conversational Agent

### `POST /chat`
Main conversational entrypoint executing the LangGraph multi-agent loop.

**Request:**
```json
{
  "message": "Find 3 tickets in Bangalore this Saturday evening near Brookefield after 6 PM under ₹1000",
  "conversation_id": "optional_conv_id",
  "city": "Bangalore"
}
```

**Response:**
```json
{
  "conversation_id": "conv_89a3f",
  "reply": "I found the ideal option for your request: Dune: Part Two at PVR: Phoenix Marketcity (IMAX 2D) at 18:30...",
  "intent": {
    "city": "Bangalore",
    "neighbourhood": "Brookefield",
    "date": "2024-11-30",
    "time_after": "18:00",
    "party_size": 3,
    "total_budget": 1000.0,
    "max_budget_per_ticket": 333.33,
    "seat_position": "centre"
  },
  "showtimes": [...],
  "seat_recommendations": [...],
  "recommendations": [...],
  "requires_approval": false,
  "agent_traces": [...]
}
```

---

## 3. Movies & Showtimes

### `POST /movies/search`
Search available movies across all healthy providers.

**Request:**
```json
{
  "city": "Bangalore",
  "query": "Dune",
  "genre": "Sci-Fi",
  "format": "IMAX"
}
```

### `POST /shows/search`
Search matching showtimes with filters for time, format, and budget.

**Request:**
```json
{
  "city": "Bangalore",
  "movie_title": "Dune: Part Two",
  "neighbourhood": "Brookefield",
  "time_after": "18:00",
  "max_budget": 500
}
```

### `GET /shows/{show_id}/seats`
Retrieve full live 2D seat map with row layouts, aisle gaps, and seat statuses.

---

## 4. Seat Intelligence

### `POST /seats/recommend`
Evaluates a seat map deterministically and returns ranked contiguous seat combinations.

**Request:**
```json
{
  "show_id": "show_1",
  "required_seats": 3,
  "seat_position_preference": "centre",
  "max_budget_per_ticket": 400,
  "allow_split": true
}
```

**Response:**
```json
{
  "show_id": "show_1",
  "required_seats": 3,
  "block_found": true,
  "best_blocks": [
    {
      "row": "E",
      "seats": ["8", "9", "10"],
      "seat_ids": ["E8", "E9", "E10"],
      "category": "Prime",
      "unit_price": 300,
      "total_price": 900,
      "score": 0.94,
      "reason": "Row E (Seats 8, 9, 10): Centrally aligned with screen center, located in slightly behind the middle..."
    }
  ]
}
```

---

## 5. Booking & Safety

### `POST /bookings/prepare`
Locks target seats for 10 minutes and computes itemized billing.

**Request:**
```json
{
  "show_id": "show_1",
  "seats": ["E8", "E9", "E10"],
  "user_email": "user@example.com",
  "user_phone": "+919876543210"
}
```

### `POST /bookings/confirm`
Explicit human confirmation endpoint verifying ticketing idempotently.

**Request:**
```json
{
  "session_id": "sess_8921a",
  "user_approved": true,
  "idempotency_key": "uuid-here"
}
```

---

## 6. Observability

### `GET /observability/providers`
Returns provider health metrics and circuit-breaker trip counts.

### `GET /observability/audit-logs`
Returns the tamper-evident audit trail of all booking state transitions.
