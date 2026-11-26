# CinePilot AI — Multi-Agent Architecture & Agent Specifications

CinePilot AI coordinates 8 specialized agents managed through a LangGraph state graph.

```mermaid
stateDiagram-v2
    [*] --> IntentAndPlanningAgent: Natural Language Request
    IntentAndPlanningAgent --> ClarificationGate: Check Completeness
    
    ClarificationGate --> UserClarification: Missing Critical Info
    UserClarification --> [*]: Prompt User
    
    ClarificationGate --> ParallelResearch: Constraints Valid
    
    state ParallelResearch {
        MovieDiscoveryAgent
        ShowtimeResearchAgent
    }
    
    ParallelResearch --> SeatIntelligenceAgent: Normalized Shows
    SeatIntelligenceAgent --> RecommendationAgent: Scored Seat Blocks
    RecommendationAgent --> ApprovalGate: Ranked Strategies
    
    ApprovalGate --> BookingSafetyAgent: User Requests Booking
    BookingSafetyAgent --> HumanConfirmationModal: Hold Seats (10 min)
    HumanConfirmationModal --> VerifiedBooking: User Approves
    VerifiedBooking --> [*]: Issue Ticket Reference
```

---

## 1. Intent & Planning Agent
- **Responsibilities**:
  - Ingests natural-language user queries and conversational history.
  - Extracts 11 structured parameters:
    - City and neighbourhood
    - Movie title, language, and certification
    - Date and time preferences (e.g. "Saturday after 6 PM" -> `18:00`)
    - Party size / ticket count (e.g. "three people" -> `3`)
    - Travel distance and theatre preferences
    - Total budget or per-ticket budget (e.g. "₹1,000 in total" -> `₹333.33/ticket`)
    - Seat position preferences (centre, slightly behind middle, back, front, any)
    - Seat categories (Classic, Prime, Recliner)
    - Accessibility requirements
    - Preferred booking provider
    - Confirmation and approval intent
  - Detects missing critical information and triggers targeted clarification prompts.
  - Formulates deterministic execution plans for downstream agents.

## 2. Movie Discovery Agent
- **Responsibilities**:
  - Searches active theatrical releases in the target city across providers.
  - Enriches metadata: synopsis, genres, duration, certification, ratings, formats (IMAX 2D, 3D, 4DX, Dolby Atmos).
  - Handles spelling variations, partial matches, and re-release titles without hallucinating.

## 3. Showtime Research Agent
- **Responsibilities**:
  - Queries active booking providers (BookMyShow, District, Simulator) in parallel.
  - Normalizes disparate vendor formats into unified `Showtime` schemas.
  - Filters by neighbourhood proximity, time of day, screen format, and budget constraints.
  - Resilient to provider timeouts with automatic graceful fallback.

## 4. Seat Intelligence Agent
- **Responsibilities**:
  - Retrieves live 2D seat maps from provider integrations.
  - Delegates to the deterministic `SeatIntelligenceEngine`.
  - Discovers contiguous available seats matching party size $N$.
  - Strictly enforces aisle boundary gaps—seats across physical aisle breaks are never grouped together.
  - Applies 2D geometric center calculations, vertical row viewing depth Gaussian scoring, and category tiers.
  - Generates split group seating fallbacks (e.g. $2 + 2$) when single contiguous blocks are unavailable.

## 5. Recommendation Agent
- **Responsibilities**:
  - Evaluates candidate shows and seat blocks across 6 optimization strategies:
    1. **Best Overall**: Optimal balance of seat quality, theatre rating, format, and price.
    2. **Cheapest Option**: Lowest total ticket cost adhering to minimum quality criteria.
    3. **Best Seats**: Highest geometric viewing score in center Prime/Recliner tiers.
    4. **Closest Theatre**: Minimal geographic travel distance.
    5. **Best Format**: Premium IMAX, 4DX, or Dolby Atmos screens.
    6. **Best Time Match**: Closest start time to user's desired schedule.
  - Synthesizes transparent, human-readable explanations detailing *why* each option was ranked.

## 6. Booking & Safety Agent
- **Responsibilities**:
  - Enforces mandatory human-in-the-loop explicit approval before any irreversible action.
  - Initiates 10-minute temporary seat locks with providers.
  - Calculates transparent itemized billing: Base ticket prices, convenience fees, and 18% GST.
  - Enforces idempotency key tracking to eliminate duplicate submissions.
  - Connects to verified provider booking endpoints or generates authorized checkout redirect URLs.
  - Handles cancellations and releases held seats back to the public pool immediately.

## 7. Notification & Monitoring Agent
- **Responsibilities**:
  - Monitors sold-out shows or high-demand contiguous seat blocks.
  - Background polling with rate-limiting and exponential backoff to avoid spamming providers.
  - Emits real-time alerts when target seats open up.

## 8. Supervisor / Orchestrator
- **Responsibilities**:
  - Manages the LangGraph state machine and typed `CinePilotState`.
  - Coordinates parallel branch executions (`asyncio.gather`).
  - Maintains detailed step execution traces including latencies and tool payloads.
  - Provides observability and diagnostics via `/api/v1/observability`.
