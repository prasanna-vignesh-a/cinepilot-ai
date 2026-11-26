# CinePilot AI — Agent Instructions

This document provides guidelines for AI agents working on the CinePilot AI project.

## Project Overview

CinePilot AI is a multi-agent AI movie discovery and ticket booking platform built with:

- **Backend**: Python 3.11+, FastAPI, LangGraph, Pydantic v2
- **Frontend**: Next.js 14, React 18, TypeScript, Tailwind CSS
- **Architecture**: Deterministic seat geometry engine + LLM-powered conversational agents

## Code Standards

### Backend (Python)

- Use **type hints** throughout (`mypy` strict compliance)
- Use **Pydantic v2** models for all data validation
- Prefer **async/await** patterns for I/O operations
- Maintain **deterministic calculations** - no LLM hallucinations in seat scoring
- Use **dependency injection** for testability

### Frontend (TypeScript/React)

- Use **TypeScript** with strict mode
- Prefer **Server Components** for data fetching
- Use **Tailwind CSS** for styling
- Handle **loading states** gracefully in the chat interface

### Agent Behavior

1. **Never hallucinate** showtimes, seat prices, or availability
2. **Always verify** against provider data before presenting options
3. **Respect the human approval barrier** - never auto-confirm bookings
4. **Preserve conversation context** across multiple turns

## Development Commands

```bash
# Backend
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000  # Start dev server
pytest tests/ -v                             # Run tests

# Frontend
cd frontend
npm run dev      # Start dev server
npm run build    # Production build
npm run lint     # Lint checks

# Docker
docker-compose up --build  # Full stack
```

## Key Files

- `backend/app/main.py` - FastAPI entry point
- `backend/app/orchestration/graph.py` - LangGraph state machine
- `backend/app/seat_engine/engine.py` - Deterministic seat intelligence
- `backend/app/models/domain.py` - Domain entities
- `frontend/src/app/page.tsx` - Main chat interface

## Testing

The test suite includes 20 tests covering:
- Seat engine geometric calculations
- Intent extraction from natural language
- Booking safety guardrails
- Provider adapter normalizations
- Orchestration state transitions

Run tests before pushing: `pytest backend/tests/ -v`

## Architecture Principles

1. **Deterministic over probabilistic** - seat calculations must be reproducible
2. **Provider isolation** - circuit breakers prevent cascading failures
3. **Human-in-the-loop** - bookings require explicit approval
4. **Zero hallucination** - all data must come from provider snapshots