# CinePilot AI — Booking Safety & Guardrails

Treating ticketing and financial commitments as high-impact external operations, CinePilot AI implements strict security and safety controls.

## 1. Mandatory Human Approval Barrier

The system can discover movies, compare cross-platform showtimes, and analyze seat geometry autonomously. However, **before any irreversible booking or payment action can occur, the workflow stops completely and demands explicit user confirmation.**

```mermaid
stateDiagram-v2
    State1: Agent Searches & Recommends
    State2: User Selects Seats
    State3: System Holds Seats (10 min)
    State4: Itemized Summary Displayed
    State5: PENDING_APPROVAL Barrier
    State6: User Explicitly Confirms
    State7: Verified Booking / Official Handoff
    State8: User Cancels / Timeout
    State9: Released to Available Pool

    State1 --> State2
    State2 --> State3
    State3 --> State4
    State4 --> State5
    State5 --> State6: User confirms with idempotency key
    State5 --> State8: User cancels or 10 min expires
    State6 --> State7
    State8 --> State9
```

### Safety Invariants:
1. **Never Treat LLM Output as Proof of Booking**:
   - Booking confirmation requires a provider-signed response containing a verified ticket reference code (e.g. `TKT-BOOKMYSHOW-89AF3`).
2. **Itemized Price Breakdown**:
   - The user is presented with a clear itemization prior to approval:
     - Base ticket amount ($N \times \text{ticket price}$)
     - Convenience fees
     - Applicable taxes (18% Integrated GST)
     - Total payable amount
3. **Idempotency Protection**:
   - Every booking session is assigned a unique UUIDv4 `idempotency_key`.
   - Repeated clicks or duplicate API calls with the same key return the existing confirmed booking rather than creating a duplicate charge.
4. **Temporary Hold Expiration**:
   - Held seats automatically expire and return to the `AVAILABLE` pool after 10 minutes if confirmation is not received.
5. **No Secret Storage**:
   - Card numbers, CVVs, UPI PINs, and bank passwords are never requested, stored, or transmitted through CinePilot AI servers.
