# CinePilot AI 🚀

> **Multi-Agent AI Movie Discovery & Ticket Booking Platform**

An intelligent, agentic platform that understands natural language movie requests, finds optimal showtimes, recommends the best seats using deterministic 2D geometry, and enables frictionless ticket booking with a human-in-the-loop safety barrier.

---

## 🎬 Features

### Natural Language Movie Assistant
Understand conversational requests like:
> *"I want to watch a movie in Bangalore this Saturday evening. Find a theatre near Brookefield, preferably after 6 PM. We are three people. Our budget is ₹1,000 in total. I prefer centre seats, slightly behind the middle."*

Extracts 11 structured parameters without inventing information and preserves conversation context.

### Multi-Agent Architecture (LangGraph)
8 specialized agents coordinate through a typed state machine:

1. **Intent & Planning Agent** - Parses natural language, extracts constraints
2. **Movie Discovery Agent** - Searches theatrical releases across providers
3. **Showtime Research Agent** - Queries providers in parallel with circuit breakers
4. **Seat Intelligence Agent** - Delegates to deterministic seat engine
5. **Recommendation Agent** - Ranks options across 6 optimization strategies
6. **Booking & Safety Agent** - Enforces human approval barrier
7. **Notification & Monitoring Agent** - Watches for seat availability
8. **Supervisor/Orchestrator** - Manages LangGraph state and traces

### Deterministic Seat Intelligence Engine
Pure Python mathematical engine for seat optimization:

- **Horizontal center alignment**: $S_h = 1 - \frac{|x_{mid} - x_{center}|}{W/2}$
- **Vertical depth Gaussian**: $S_v = \exp\left(-0.5 \left(\frac{d - d_{ideal}}{\sigma}\right)^2\right)$
- **Aisle gap enforcement**: Sliding window checks physical column continuity
- **Split-group fallbacks**: $(2+2)$ or $(2+1)$ seating patterns

### Multi-Strategy Recommendations
| Strategy | Description |
|----------|-------------|
| **Best Overall** | Optimal balance of seat quality, theatre rating, format, price |
| **Cheapest** | Lowest total cost with minimum quality |
| **Best Seats** | Highest geometric viewing score in Prime/Recliner tiers |
| **Closest Theatre** | Minimal travel distance |
| **Best Format** | Premium IMAX, 4DX, or Dolby Atmos screens |
| **Best Time Match** | Closest to desired schedule |

### Booking Safety Guardrails
- ✅ **Mandatory human approval** before any booking action
- ✅ **10-minute temporary seat hold** with automatic release
- ✅ **Itemized pricing**: Base fare, convenience fees, 18% GST
- ✅ **Idempotency keys** prevent duplicate charges
- ✅ **Verified ticket references** (TKT-PROVIDER-HASH)

### Provider Integration Layer
Uniform adapter abstraction supporting:
- BookMyShow (real API with checkout handoff)
- District (real API with checkout handoff)
- High-Fidelity Simulator (sandbox with direct booking)

All providers protected by circuit breakers and capability flags.

---

## 🏗️ Architecture

```mermaid
graph TD
    Client[Next.js Web Client] -->|REST / SSE / WebSockets| API[FastAPI Gateway]
    
    subgraph MultiAgent[LangGraph Multi-Agent Orchestration]
        API --> Intent[Intent & Planning Agent]
        Intent --> Discovery[Movie Discovery Agent]
        Intent --> Showtime[Showtime Research Agent]
        Discovery & Showtime --> SeatAgent[Seat Intelligence Agent]
        SeatAgent --> RecAgent[Recommendation Agent]
        RecAgent --> BookingSafety[Booking Safety Agent]
        BookingSafety --> Gate{Human Approval Barrier}
        Gate -->|Approved| ProviderBooking[Verified Booking]
    end

    subgraph DeterministicEngine[Deterministic Python Engines]
        SeatAgent --> SeatEngine[2D Seat Intelligence Engine]
        RecAgent --> RecEngine[Multi-Criteria Decision Engine]
    end

    subgraph ProviderLayer[Provider Adapters]
        Showtime --> Registry[Provider Registry & Circuit Breaker]
        Registry --> BMS[BookMyShow Adapter]
        Registry --> District[District Adapter]
        Registry --> Sim[Simulator Adapter]
    end
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose

### Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Start the development server
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:3000`.

### Docker Deployment

```bash
docker-compose up --build
```

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/chat` | POST | Main conversational entrypoint |
| `/api/v1/movies/search` | POST | Search movies by city/query |
| `/api/v1/shows/search` | POST | Search showtimes with filters |
| `/api/v1/shows/{show_id}/seats` | GET | Get live 2D seat map |
| `/api/v1/seats/recommend` | POST | Get ranked seat recommendations |
| `/api/v1/bookings/prepare` | POST | Lock seats for 10 minutes |
| `/api/v1/bookings/confirm` | POST | Confirm with user approval |
| `/api/v1/observability/providers` | GET | Provider health metrics |
| `/api/v1/observability/audit-logs` | GET | Tamper-evident audit trail |

Full API documentation: [docs/api.md](docs/api.md)

---

## 🧪 Testing

```bash
# Run all tests
npm test  # or: python -m pytest backend/tests/ -v

# Test coverage: 20 tests covering all core engines
# - Seat geometry calculations
# - Intent extraction
# - Booking safety invariants
# - Provider normalizations
# - Orchestration state transitions
```

---

## 📁 Project Structure

```
cinepilot-ai/
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── agents/          # 8 LangGraph agents
│   │   ├── api/             # REST API endpoints
│   │   ├── orchestration/   # State machine & graph
│   │   ├── providers/       # Adapter layer
│   │   ├── seat_engine/     # Deterministic geometry
│   │   ├── recommendations/ # Multi-criteria engine
│   │   └── main.py
│   └── tests/
│
├── frontend/                # Next.js 14 React frontend
│   ├── src/app/             # Pages (Expo Router-style)
│   ├── src/components/      # UI components
│   └── src/lib/             # Types & API client
│
├── infrastructure/          # Docker & scripts
│   ├── docker/
│   └── scripts/
│
├── docs/                    # Documentation
│
└── docker-compose.yml
```

---

## ⚙️ Configuration

Set environment variables in `.env` (copy from `.env.example`):

```bash
HOST=0.0.0.0
PORT=8000
DEFAULT_CITY=Bangalore
BOOKMYSHOW_ENABLED=true
DISTRICT_ENABLED=true
SIMULATOR_ENABLED=true
SEAT_LOCK_MINUTES=10
```

---

## 📚 Documentation

- [Architecture Overview](docs/architecture.md) - System design & data flow
- [Agent Specifications](docs/agents.md) - Multi-agent workflow details
- [Provider Integrations](docs/provider-integrations.md) - Adapter capabilities matrix
- [Booking Safety](docs/booking-safety.md) - Human-in-the-loop guardrails
- [API Reference](docs/api.md) - REST endpoint documentation

---

## 🛡️ Provider Capability Matrix

| Feature | BookMyShow | District | Simulator |
|---------|------------|----------|-----------|
| City Discovery | ✅ | ✅ | ✅ |
| Movie Search & Metadata | ✅ | ✅ | ✅ |
| Showtime Schedules | ✅ | ✅ | ✅ |
| Live 2D Seat Maps | ✅ | ✅ | ✅ |
| Real-Time Seat Availability | ✅ | ✅ | ✅ |
| Seat Hold Session (10 min) | ✅ | ✅ | ✅ |
| Official Checkout Handoff | ✅ | ✅ | ✅ |
| Direct Sandbox Booking | 🔒 Handoff | 🔒 Handoff | ✅ |

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `pytest backend/tests/`
5. Submit a pull request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 👥 Authors

CinePilot AI Team

🤖 Generated with [Claude Code](https://claude.com/claude-code)