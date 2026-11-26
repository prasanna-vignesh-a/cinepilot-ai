# CinePilot AI — System Architecture

## 1. High-Level Architecture Overview

CinePilot AI is an agentic movie discovery and ticket booking platform designed with a clean separation of concerns:
- **Client Presentation Layer**: Next.js 14, React 18, Tailwind CSS, Dark Cinematic Design System.
- **API & Orchestration Layer**: FastAPI (Python 3.12+), LangGraph state machine, typed state routing.
- **Deterministic Compute Layer**: Standalone 2D geometric seat intelligence engine, multi-criteria recommendation engine.
- **Provider Adapter Layer**: Resilient, circuit-breaker-protected integrations for BookMyShow, District, and High-Fidelity Simulator.
- **Persistence & Audit Layer**: Thread-safe transactional store, itemized pricing calculations, and immutable audit logs.

```mermaid
graph TD
    Client[Next.js Web Client] -->|REST / SSE / WebSockets| API[FastAPI Application Gateway]
    
    subgraph MultiAgent[LangGraph Multi-Agent Orchestration Layer]
        API --> Intent[Intent & Planning Agent]
        Intent --> Discovery[Movie Discovery Agent]
        Intent --> Showtime[Showtime Research Agent]
        Discovery & Showtime --> Normalizer[Provider Result Normalizer]
        Normalizer --> SeatAgent[Seat Intelligence Agent]
        SeatAgent --> RecAgent[Recommendation Agent]
        RecAgent --> BookingSafety[Booking & Safety Guardrail Agent]
        BookingSafety --> Gate{Human Approval Barrier}
        Gate -->|Approved| ProviderBooking[Verified Provider Ticketing]
        Gate -->|Awaiting| UserConfirm[Request User Approval]
    end

    subgraph DeterministicEngine[Deterministic Python Engines]
        SeatAgent --> SeatEngine[2D Geometric Seat Intelligence Engine]
        RecAgent --> RecEngine[Multi-Criteria Decision Engine]
    end

    subgraph ProviderLayer[Provider Integration Layer]
        Showtime --> Registry[Provider Registry & Circuit Breaker]
        Registry --> BMS[BookMyShow Adapter]
        Registry --> District[District Adapter]
        Registry --> Sim[Sandbox Simulator Adapter]
    end

    subgraph Storage[Data & Audit Store]
        ProviderBooking --> Audit[Immutable Audit Logger]
        ProviderBooking --> SessionStore[Booking Session Store]
    end
```

## 2. Key Architecture Principles

1. **Separation of LLM Reasoning and Deterministic Operations**:
   - LLMs are utilized exclusively where natural-language understanding, intent disambiguation, and human-friendly synthesis provide distinct value.
   - All critical calculations—including contiguous seat detection, aisle boundaries, Euclidean/Manhattan geometric scoring, budget compliance, GST tax calculations, and booking state transitions—are strictly deterministic Python routines.
2. **Provider Isolation**:
   - External provider logic is completely encapsulated within discrete adapters implementing `BaseBookingProvider`.
   - Each provider adapter executes independently; timeouts, network failures, or structural changes on one platform never bring down or block queries on working providers.
3. **Zero Hallucination Invariants**:
   - The system never fabricates showtimes, seat maps, ticket prices, convenience fees, or booking references.
   - Seat availability is strictly fetched from provider snapshots.

## 3. Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Next.js Interface
    participant Graph as LangGraph Orchestrator
    participant Intent as Intent Agent
    participant Providers as Provider Adapters
    participant SeatEngine as Seat Intelligence Engine
    participant Safety as Booking Safety Agent

    User->>UI: "3 tickets in Bangalore Saturday after 6 PM under ₹1000"
    UI->>Graph: POST /api/v1/chat
    Graph->>Intent: Parse natural language & extract constraints
    Intent-->>Graph: city="Bangalore", nh="Brookefield", date=Sat, time>=18:00, party=3, budget=1000
    
    par Query Providers
        Graph->>Providers: Search movies & showtimes (BMS, District, Sim)
        Providers-->>Graph: Normalized Showtimes List
    end

    Graph->>SeatEngine: Analyze 2D Seat Map (Rows, Aisle Gaps, Center Geometry)
    SeatEngine-->>Graph: Top Contiguous Blocks (e.g. Row E, 8-9-10, score: 0.94)

    Graph->>Safety: Prepare booking session & calculate itemized fees
    Safety-->>Graph: Status: PENDING_APPROVAL (10-min seat hold)

    Graph-->>UI: Display Recommendations & Explicit Confirmation Request
    User->>UI: Click "Approve & Complete Booking"
    UI->>Graph: POST /api/v1/bookings/confirm (session_id, user_approved=true)
    Graph->>Safety: Verify Idempotency & Issue Ticket
    Safety-->>UI: Verified Ticket Reference (TKT-BMS-89AF3) with Barcode / QR Code
```
