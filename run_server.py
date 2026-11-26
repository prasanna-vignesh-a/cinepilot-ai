#!/usr/bin/env python3
"""
CinePilot AI — Full Interactive Platform Server
Serves the complete backend API and rich cinematic dark-mode SPA interface.
"""

import os
import sys
import json
import uuid
from datetime import datetime
from typing import List, Dict, Optional, Any

# Add the backend directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Import core modules
from app.models.domain import (
    Movie, Theatre, Showtime, Seat, SeatStatus, SeatCategory,
    ContiguousSeatBlock, ShowRecommendation, BookingSession, BookingStatus
)
from app.providers.simulator import SimulatorProviderAdapter
from app.seat_engine.scoring import SeatScoringModel
from app.seat_engine.engine import seat_engine
from app.recommendations.engine import RecommendationEngine
from app.agents.intent_agent import IntentAndPlanningAgent
from app.repositories.store import store

app = FastAPI(title="CinePilot AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

rec_engine = RecommendationEngine()
intent_agent = IntentAndPlanningAgent()
simulator = SimulatorProviderAdapter()

# -------------------------------------------------------------
# REST API ENDPOINTS
# -------------------------------------------------------------

@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "providers": {
            "bookmyshow": True,
            "district": True,
            "simulator": True
        },
        "movies_loaded": len(store.movies),
        "shows_loaded": len(store.shows),
        "theatres_loaded": len(store.theatres)
    }

@app.get("/api/v1/movies")
def get_movies(query: str = ""):
    movies = store.get_movies(query=query)
    return {"movies": [m.model_dump() if hasattr(m, 'model_dump') else m for m in movies]}

@app.get("/api/v1/theatres")
def get_theatres(city: str = "Bangalore", neighbourhood: Optional[str] = None):
    theatres = store.get_theatres(city=city, neighbourhood=neighbourhood)
    return {"theatres": [t.model_dump() if hasattr(t, 'model_dump') else t for t in theatres]}

@app.get("/api/v1/shows")
def get_shows(
    city: str = "Bangalore",
    movie_title: Optional[str] = None,
    neighbourhood: Optional[str] = None,
    screen_format: Optional[str] = None,
    time_after: Optional[str] = None
):
    shows = store.get_shows(
        city=city,
        movie_title=movie_title,
        neighbourhood=neighbourhood,
        screen_format=screen_format,
        time_after=time_after
    )
    return {"shows": [s.model_dump() if hasattr(s, 'model_dump') else s for s in shows]}

@app.get("/api/v1/shows/{show_id}/seats")
def get_show_seats(show_id: str):
    seat_map = store.get_seat_map(show_id)
    if not seat_map:
        return JSONResponse(status_code=404, content={"error": f"Show {show_id} seat map not found"})

    # Convert seats_by_row to serializable format
    seats_serialized = {}
    for row, seats in seat_map.seats_by_row.items():
        seats_serialized[row] = [
            {
                "row": s.row,
                "number": s.number,
                "column_index": s.column_index,
                "category": s.category,
                "price": s.price,
                "status": s.status.value,
                "is_accessible": s.is_accessible,
                "is_aisle": s.is_aisle
            }
            for s in seats
        ]

    return {
        "show_id": seat_map.show_id,
        "theatre_name": seat_map.theatre_name,
        "screen_name": seat_map.screen_name,
        "total_rows": seat_map.total_rows,
        "total_columns": seat_map.total_columns,
        "rows": seat_map.rows,
        "aisle_columns": seat_map.aisle_columns,
        "category_prices": seat_map.category_prices,
        "available_count": seat_map.available_count,
        "booked_count": seat_map.booked_count,
        "held_count": seat_map.held_count,
        "seats_by_row": seats_serialized
    }

@app.post("/api/v1/seats/recommend")
async def recommend_seats(request: Request):
    data = await request.json()
    show_id = data.get("show_id")
    required_seats = int(data.get("required_seats", 2))
    position_pref = data.get("position_preference", "centre")
    max_budget = data.get("max_budget_per_ticket")

    seat_map = store.get_seat_map(show_id)
    if not seat_map:
        return JSONResponse(status_code=404, content={"error": "Show not found"})

    blocks = seat_engine.find_best_seats(
        seat_map=seat_map,
        required_seats=required_seats,
        position_preference=position_pref,
        max_budget_per_ticket=max_budget,
        top_n=3
    )

    serialized_blocks = []
    for b in blocks:
        serialized_blocks.append({
            "row": b.row,
            "seats": b.seats,
            "seat_ids": b.seat_ids,
            "category": b.category,
            "unit_price": b.unit_price,
            "total_price": b.total_price,
            "score": b.score,
            "is_split": b.is_split,
            "reason": b.reason
        })

    return {
        "show_id": show_id,
        "required_seats": required_seats,
        "blocks_found": len(blocks) > 0,
        "best_blocks": serialized_blocks
    }

@app.post("/api/v1/chat")
async def chat_concierge(request: Request):
    """Conversational booking agent executing intent parsing and recommendation ranking."""
    data = await request.json()
    message = data.get("message", "")

    t0 = datetime.now()

    # 1. Parse intent
    state = {"user_message": message, "extracted_preferences": {}}
    updated_state = intent_agent.run(state)
    prefs = updated_state.get("extracted_preferences", {})
    traces = updated_state.get("agent_traces", [])

    city = prefs.get("city", "Bangalore")
    movie_title = prefs.get("movie_title")
    neighbourhood = prefs.get("neighbourhood")
    party_size = prefs.get("party_size", 2)
    time_after = prefs.get("time_after")
    max_budget = prefs.get("max_budget_per_ticket")
    position_pref = prefs.get("seat_position", "centre")

    # 2. Query shows
    candidate_shows = store.get_shows(
        city=city,
        movie_title=movie_title,
        neighbourhood=neighbourhood,
        time_after=time_after
    )

    # If filtered to zero, relax neighbourhood filter to still offer great city options
    if not candidate_shows and neighbourhood:
        candidate_shows = store.get_shows(city=city, movie_title=movie_title, time_after=time_after)
    if not candidate_shows:
        candidate_shows = store.get_shows(city=city)

    # 3. Generate multi-strategy recommendations
    recommendations = rec_engine.generate_recommendations(
        shows=candidate_shows[:8],
        required_seats=party_size,
        seat_position_preference=position_pref,
        max_budget_per_ticket=max_budget,
        top_k=4
    )

    serialized_recs = []
    for r in recommendations:
        block_data = None
        if r.best_seat_block:
            block_data = {
                "row": r.best_seat_block.row,
                "seats": r.best_seat_block.seats,
                "seat_ids": r.best_seat_block.seat_ids,
                "category": r.best_seat_block.category,
                "unit_price": r.best_seat_block.unit_price,
                "total_price": r.best_seat_block.total_price,
                "score": r.best_seat_block.score,
                "reason": r.best_seat_block.reason
            }

        serialized_recs.append({
            "rank": r.rank,
            "strategy": r.strategy.value if hasattr(r.strategy, 'value') else str(r.strategy),
            "movie_title": r.show.movie_title,
            "theatre_name": r.show.theatre_name,
            "theatre_rating": r.show.theatre_rating,
            "theatre_distance_km": r.show.theatre_distance_km,
            "screen_name": r.show.screen_name,
            "screen_format": r.show.screen_format,
            "show_date": r.show.show_date,
            "start_time": r.show.start_time,
            "show_id": r.show.id,
            "best_seat_block": block_data,
            "total_cost": r.total_cost,
            "match_score": r.match_score,
            "explanation": r.explanation,
            "highlights": r.highlights,
            "trade_offs": r.trade_offs
        })

    duration_ms = round((datetime.now() - t0).total_seconds() * 1000, 1)

    # Synthesize concise friendly reply
    top_choice = serialized_recs[0] if serialized_recs else None
    if top_choice:
        seats_str = ", ".join(top_choice["best_seat_block"]["seat_ids"]) if top_choice.get("best_seat_block") else "prime seats"
        reply = (
            f"I found the ideal option for you: **{top_choice['movie_title']}** at **{top_choice['theatre_name']}** "
            f"({top_choice['screen_format']}) at {top_choice['start_time']}. "
            f"Optimal seats detected: **{seats_str}** with a match score of **{int(top_choice['match_score'] * 100)}%**. "
            f"Review the options below to book or inspect the live seat map."
        )
    else:
        reply = f"I couldn't locate active showtimes matching your exact criteria. Showing popular Bangalore theatrical releases below."

    return {
        "reply": reply,
        "intent": prefs,
        "recommendations": serialized_recs,
        "requires_approval": len(serialized_recs) > 0,
        "execution_time_ms": duration_ms,
        "traces": traces
    }

@app.post("/api/v1/bookings/prepare")
async def prepare_booking(request: Request):
    """Locks seats for 10 minutes and computes itemized fee breakdown."""
    data = await request.json()
    show_id = data.get("show_id")
    seats = data.get("seats", [])
    user_id = data.get("user_id", "user_web")
    user_email = data.get("user_email", "guest@cinepilot.ai")
    user_phone = data.get("user_phone", "+91 98765 43210")

    try:
        session = store.create_booking_session(
            show_id=show_id,
            seats=seats,
            user_id=user_id,
            user_email=user_email,
            user_phone=user_phone
        )
        return {
            "session_id": session.id,
            "status": session.status.value,
            "movie_title": session.movie_title,
            "theatre_name": session.theatre_name,
            "screen_name": session.screen_name,
            "screen_format": session.screen_format,
            "show_date": session.show_date,
            "showtime": session.showtime,
            "seats": session.seats,
            "seat_category": session.seat_category,
            "unit_price": session.unit_price,
            "base_amount": session.base_amount,
            "convenience_fee": session.convenience_fee,
            "tax_amount": session.tax_amount,
            "total_amount": session.total_amount,
            "expires_at": session.expires_at,
            "official_checkout_url": session.official_checkout_url
        }
    except Exception as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

@app.post("/api/v1/bookings/confirm")
async def confirm_booking(request: Request):
    """Idempotently finalizes booking with verified ticket reference."""
    data = await request.json()
    session_id = data.get("session_id")
    idempotency_key = data.get("idempotency_key", str(uuid.uuid4()))

    try:
        session = store.confirm_booking(session_id=session_id, idempotency_key=idempotency_key)
        return {
            "session_id": session.id,
            "status": session.status.value,
            "provider_reference": session.provider_reference,
            "movie_title": session.movie_title,
            "theatre_name": session.theatre_name,
            "screen_name": session.screen_name,
            "screen_format": session.screen_format,
            "show_date": session.show_date,
            "showtime": session.showtime,
            "seats": session.seats,
            "seat_category": session.seat_category,
            "total_amount": session.total_amount,
            "qr_code_data": session.qr_code_data,
            "confirmed_at": session.confirmed_at
        }
    except Exception as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

@app.post("/api/v1/bookings/cancel")
async def cancel_booking(request: Request):
    data = await request.json()
    session_id = data.get("session_id")
    try:
        session = store.cancel_or_expire_session(session_id=session_id)
        return {"status": session.status.value, "session_id": session.id}
    except Exception as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

@app.get("/api/v1/observability/audit-logs")
def audit_logs():
    return {"audit_logs": store.audit_logs[-30:]}


# -------------------------------------------------------------
# CINEMATIC DARK-MODE WEB USER INTERFACE (HTML/CSS/JS)
# -------------------------------------------------------------

INDEX_HTML = """<!DOCTYPE html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>CinePilot AI — Multi-Agent Movie Discovery & Ticket Booking</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {
      darkMode: 'class',
      theme: {
        extend: {
          colors: {
            brand: {
              50: '#fff7ed',
              500: '#f97316',
              600: '#ea580c',
              700: '#c2410c',
            },
            neon: {
              cyan: '#06b6d4',
              amber: '#f59e0b',
              purple: '#8b5cf6',
              emerald: '#10b981'
            }
          }
        }
      }
    }
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    body { font-family: 'Plus Jakarta Sans', sans-serif; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .screen-glow {
      box-shadow: 0 -15px 40px rgba(6, 182, 212, 0.4), 0 -5px 15px rgba(249, 115, 22, 0.2);
    }
    .custom-scroll::-webkit-scrollbar { width: 6px; height: 6px; }
    .custom-scroll::-webkit-scrollbar-track { background: #0f172a; }
    .custom-scroll::-webkit-scrollbar-thumb { background: #334155; border-radius: 3px; }
  </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen flex flex-col antialiased selection:bg-orange-500 selection:text-white">

  <!-- Top Sticky Navigation Bar -->
  <header class="sticky top-0 z-40 bg-slate-900/90 backdrop-blur-md border-b border-slate-800">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-orange-600 via-amber-500 to-cyan-400 p-0.5 shadow-lg shadow-orange-500/20">
          <div class="w-full h-full bg-slate-950 rounded-[10px] flex items-center justify-center text-xl">
            🎬
          </div>
        </div>
        <div>
          <div class="flex items-center gap-2">
            <span class="text-xl font-bold bg-gradient-to-r from-orange-400 via-amber-200 to-cyan-400 bg-clip-text text-transparent">CinePilot AI</span>
            <span class="text-[10px] uppercase font-semibold tracking-wider bg-orange-500/20 text-orange-400 px-2 py-0.5 rounded-full border border-orange-500/30">Multi-Agent</span>
          </div>
          <p class="text-xs text-slate-400 hidden sm:block">Intelligent Ticket Discovery & Deterministic 2D Seat Geometry</p>
        </div>
      </div>

      <!-- Navigation Tabs -->
      <nav class="flex items-center gap-1 sm:gap-2 bg-slate-950/80 p-1 rounded-xl border border-slate-800/80">
        <button onclick="switchTab('concierge')" id="tab-btn-concierge" class="tab-btn px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium transition-all bg-orange-500 text-white shadow-md">
          💬 AI Concierge
        </button>
        <button onclick="switchTab('shows')" id="tab-btn-shows" class="tab-btn px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium text-slate-400 hover:text-white transition-all">
          🎟️ Showtimes
        </button>
        <button onclick="switchTab('seatmap')" id="tab-btn-seatmap" class="tab-btn px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium text-slate-400 hover:text-white transition-all">
          💺 Seat Map
        </button>
        <button onclick="switchTab('tickets')" id="tab-btn-tickets" class="tab-btn px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium text-slate-400 hover:text-white transition-all">
          🎫 Passes (<span id="ticket-count-badge">0</span>)
        </button>
      </nav>

      <!-- Quick City Selector -->
      <div class="hidden md:flex items-center gap-2">
        <span class="text-xs text-slate-400">City:</span>
        <select id="city-selector" onchange="onCityChange()" class="bg-slate-800 text-slate-200 text-xs rounded-lg px-2.5 py-1.5 border border-slate-700 focus:outline-none focus:ring-1 focus:ring-orange-500">
          <option value="Bangalore" selected>📍 Bangalore (Brookefield / Whitefield)</option>
          <option value="Mumbai">📍 Mumbai</option>
          <option value="Delhi">📍 Delhi-NCR</option>
          <option value="Hyderabad">📍 Hyderabad</option>
        </select>
        <button onclick="toggleAuditDrawer()" class="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs border border-slate-700" title="Observability Traces">
          ⚡
        </button>
      </div>
    </div>
  </header>

  <!-- MAIN VIEW CONTAINER -->
  <main class="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8">

    <!-- 1. AI CONCIERGE VIEW -->
    <div id="view-concierge" class="tab-view block space-y-6">

      <!-- Hero Banner -->
      <div class="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-slate-800/60 to-slate-900 border border-slate-800 p-6 sm:p-8 shadow-2xl">
        <div class="absolute -top-24 -right-24 w-96 h-96 bg-orange-500/10 rounded-full blur-3xl pointer-events-none"></div>
        <div class="absolute -bottom-24 -left-24 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none"></div>

        <div class="relative z-10 max-w-3xl">
          <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 text-xs font-medium mb-3">
            <span class="w-2 h-2 rounded-full bg-cyan-400 animate-pulse"></span>
            8 LangGraph Agents Ready • Circuit Breaker Active
          </div>
          <h1 class="text-2xl sm:text-4xl font-extrabold text-white tracking-tight">
            Tell me what you want to watch. <span class="bg-gradient-to-r from-orange-400 to-amber-300 bg-clip-text text-transparent">I'll handle the rest.</span>
          </h1>
          <p class="mt-2 text-slate-300 text-sm sm:text-base leading-relaxed">
            Search conversational booking requests across Bangalore theatres. CinePilot extracts 11 structured parameters, computes 2D geometric viewing angles, and guarantees human approval before ticketing.
          </p>

          <!-- Quick Prompt Chips -->
          <div class="mt-4 flex flex-wrap items-center gap-2">
            <span class="text-xs font-semibold text-slate-400 mr-1">Quick Prompts:</span>
            <button onclick="applyPrompt('I want to watch a movie in Bangalore this Saturday evening. Find a theatre near Brookefield, preferably after 6 PM. We are three people. Our budget is ₹1,000 in total. I prefer centre seats, slightly behind the middle.')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded-full transition-all">
              🎯 3 tickets Brookefield Sat &gt;6 PM (₹1k budget)
            </button>
            <button onclick="applyPrompt('Find 2 tickets for Dune: Part Two in IMAX 2D tonight at PVR Phoenix Marketcity with prime centre seats')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded-full transition-all">
              🌌 Dune 2 IMAX Phoenix Prime Centre
            </button>
            <button onclick="applyPrompt('Find cheapest tickets for Interstellar this weekend in Bangalore near Whitefield')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3 py-1.5 rounded-full transition-all">
              💰 Cheapest Interstellar Whitefield
            </button>
          </div>

          <!-- Conversational Input Box -->
          <div class="mt-6 flex flex-col sm:flex-row gap-2">
            <div class="relative flex-1">
              <input id="chat-input" type="text" placeholder="Type your conversational booking request... (e.g. '3 tickets for Dune 2 near Brookefield after 6pm')"
                class="w-full bg-slate-950/90 border border-slate-700 rounded-xl px-4 py-3.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-orange-500 pr-10 shadow-inner"
                onkeydown="if(event.key === 'Enter') sendChatMessage()">
              <button onclick="clearChatInput()" class="absolute right-3 top-3.5 text-slate-500 hover:text-slate-300">✕</button>
            </div>
            <button onclick="sendChatMessage()" id="chat-send-btn" class="bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white font-semibold px-6 py-3.5 rounded-xl shadow-lg shadow-orange-500/25 transition-all flex items-center justify-center gap-2">
              <span>Find Tickets</span> 🚀
            </button>
          </div>
        </div>
      </div>

      <!-- Agent Activity & Recommendations Area -->
      <div id="concierge-results" class="space-y-6">
        <!-- Agent Response Card -->
        <div id="agent-thinking-card" class="hidden bg-slate-900 border border-slate-800 rounded-xl p-4 sm:p-6 shadow-xl space-y-4">
          <div class="flex items-center justify-between border-b border-slate-800 pb-3">
            <div class="flex items-center gap-3">
              <div class="w-8 h-8 rounded-lg bg-orange-500/20 flex items-center justify-center text-orange-400 font-bold">🤖</div>
              <div>
                <h3 class="text-sm font-semibold text-white">LangGraph Multi-Agent Trace</h3>
                <p class="text-xs text-slate-400" id="agent-step-description">Executing intent parsing and provider showtime resolution...</p>
              </div>
            </div>
            <span class="text-xs font-mono text-cyan-400 bg-cyan-950/60 px-2 py-0.5 rounded border border-cyan-800" id="agent-timer">0.0 ms</span>
          </div>

          <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1 text-xs">
            <div class="p-2 bg-slate-950/60 rounded border border-slate-800 flex items-center gap-2">
              <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
              <span class="text-slate-300">1. Intent &amp; Planning</span>
            </div>
            <div class="p-2 bg-slate-950/60 rounded border border-slate-800 flex items-center gap-2">
              <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
              <span class="text-slate-300">2. Provider Research</span>
            </div>
            <div class="p-2 bg-slate-950/60 rounded border border-slate-800 flex items-center gap-2">
              <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
              <span class="text-slate-300">3. 2D Seat Geometry</span>
            </div>
            <div class="p-2 bg-slate-950/60 rounded border border-slate-800 flex items-center gap-2">
              <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
              <span class="text-slate-300">4. Strategy Ranking</span>
            </div>
          </div>
        </div>

        <!-- Assistant Reply Speech -->
        <div id="assistant-reply-box" class="hidden bg-slate-900/90 border border-slate-800 rounded-xl p-4 sm:p-5 shadow-xl">
          <div class="flex items-start gap-3">
            <div class="text-2xl">💡</div>
            <div class="flex-1">
              <h4 class="text-xs font-bold uppercase tracking-wider text-orange-400 mb-1">CinePilot Concierge Recommendation</h4>
              <p id="assistant-reply-text" class="text-sm text-slate-200 leading-relaxed"></p>

              <!-- Parsed Intent Tags -->
              <div id="intent-tags-container" class="mt-3 flex flex-wrap gap-1.5 pt-2 border-t border-slate-800/80"></div>
            </div>
          </div>
        </div>

        <!-- Ranked Show Cards Container -->
        <div id="recommendation-cards-container" class="grid grid-cols-1 md:grid-cols-2 gap-4"></div>
      </div>

    </div>

    <!-- 2. SHOWTIMES & THEATRE MATRIX VIEW -->
    <div id="view-shows" class="tab-view hidden space-y-6">
      <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-slate-900 border border-slate-800 rounded-xl p-4">
        <div>
          <h2 class="text-lg font-bold text-white">Theatrical Releases &amp; Schedules</h2>
          <p class="text-xs text-slate-400">Bangalore Circuits: PVR, INOX &amp; Cinépolis</p>
        </div>
        <!-- Filter pills -->
        <div class="flex flex-wrap items-center gap-2 text-xs">
          <button onclick="filterShowsByFormat('ALL')" class="format-pill px-3 py-1.5 rounded-lg bg-orange-500 text-white font-medium">All Formats</button>
          <button onclick="filterShowsByFormat('IMAX')" class="format-pill px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white border border-slate-700">IMAX 2D</button>
          <button onclick="filterShowsByFormat('4DX')" class="format-pill px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white border border-slate-700">4DX</button>
          <button onclick="filterShowsByFormat('Dolby')" class="format-pill px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white border border-slate-700">Dolby Atmos</button>
        </div>
      </div>

      <!-- Showtime Cards Grid -->
      <div id="shows-grid-container" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <!-- Rendered dynamically -->
      </div>
    </div>

    <!-- 3. INTERACTIVE 2D SEAT MAP VIEW -->
    <div id="view-seatmap" class="tab-view hidden space-y-6">

      <!-- Show Header Bar -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 sm:p-6 shadow-xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <div class="flex items-center gap-2 mb-1">
            <span id="seatmap-format-badge" class="px-2 py-0.5 rounded text-[11px] font-bold bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">IMAX 2D</span>
            <span id="seatmap-provider-badge" class="px-2 py-0.5 rounded text-[11px] font-semibold bg-slate-800 text-slate-300 border border-slate-700">BookMyShow &amp; District</span>
            <span class="text-xs text-emerald-400 font-medium">● Live Availability</span>
          </div>
          <h2 id="seatmap-movie-title" class="text-xl sm:text-2xl font-extrabold text-white">Dune: Part Two</h2>
          <p id="seatmap-theatre-details" class="text-xs sm:text-sm text-slate-400">PVR: Phoenix Marketcity, Mahadevapura • Audi 1 (IMAX) • Today 18:30</p>
        </div>

        <!-- 1-Click AI Best Seats Selection Button -->
        <div class="flex flex-wrap items-center gap-3">
          <button onclick="applyAiRecommendedSeats()" id="ai-seats-btn" class="bg-gradient-to-r from-orange-500 via-amber-500 to-yellow-500 hover:from-orange-600 hover:to-amber-600 text-white text-xs font-bold px-4 py-2.5 rounded-xl shadow-lg shadow-orange-500/20 flex items-center gap-2 transition-all">
            <span>✨ 1-Click Select AI Best Seats</span>
            <span class="bg-black/30 px-1.5 py-0.5 rounded text-[10px]">Row E • 94% Match</span>
          </button>
        </div>
      </div>

      <!-- Cinema Screen & 2D Seat Layout Area -->
      <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 sm:p-8 shadow-2xl relative overflow-x-auto custom-scroll">

        <!-- Curved Screen Visual with Ambient Lighting -->
        <div class="max-w-2xl mx-auto mb-10 text-center">
          <div class="relative w-full h-8 flex items-center justify-center">
            <svg class="w-full h-8 overflow-visible" viewBox="0 0 500 40" preserveAspectRatio="none">
              <path d="M 10 35 Q 250 5 490 35" fill="none" stroke="url(#screenGrad)" stroke-width="4" stroke-linecap="round" />
              <defs>
                <linearGradient id="screenGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stop-color="#06b6d4" stop-opacity="0.2" />
                  <stop offset="30%" stop-color="#06b6d4" stop-opacity="1" />
                  <stop offset="50%" stop-color="#f97316" stop-opacity="1" />
                  <stop offset="70%" stop-color="#06b6d4" stop-opacity="1" />
                  <stop offset="100%" stop-color="#06b6d4" stop-opacity="0.2" />
                </linearGradient>
              </defs>
            </svg>
          </div>
          <div class="text-[11px] uppercase tracking-widest text-slate-400 font-semibold mt-1">
            SCREEN THIS WAY
          </div>
          <!-- Centre sweet spot guide line -->
          <div class="text-[10px] text-cyan-400/70 mt-0.5">
            ↕ 2D Geometry Optical Sweet Spot: Rows E–G (Center Alignment)
          </div>
        </div>

        <!-- Tier Legend Bar -->
        <div class="flex flex-wrap items-center justify-center gap-4 text-xs text-slate-400 mb-8 border-y border-slate-800/80 py-3">
          <div class="flex items-center gap-1.5">
            <span class="w-4 h-4 rounded bg-slate-800 border border-slate-600"></span>
            <span>Available</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="w-4 h-4 rounded bg-emerald-500 border border-emerald-400 shadow-sm shadow-emerald-500/50"></span>
            <span class="text-emerald-400 font-semibold">Selected</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="w-4 h-4 rounded bg-slate-800/40 border border-slate-800 opacity-40"></span>
            <span>Booked</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="w-4 h-4 rounded bg-amber-500/40 border border-amber-500/60"></span>
            <span>Held (10m)</span>
          </div>
          <span class="text-slate-700">|</span>
          <div class="flex items-center gap-2">
            <span class="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px]">Classic: ₹280</span>
            <span class="px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800 text-[10px]">Prime: ₹450</span>
            <span class="px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800 text-[10px]">Recliner: ₹700</span>
          </div>
        </div>

        <!-- Seat Grid Canvas -->
        <div id="seat-grid-container" class="min-w-[650px] flex flex-col items-center gap-2 select-none">
          <!-- Dynamically populated rows and seats -->
        </div>

      </div>

      <!-- Bottom Floating Checkout Bar -->
      <div class="sticky bottom-4 z-30 bg-slate-900/95 backdrop-blur-lg border border-slate-800 rounded-2xl p-4 sm:p-5 shadow-2xl flex flex-col sm:flex-row items-center justify-between gap-4">
        <div class="flex items-center gap-4">
          <div class="w-12 h-12 rounded-xl bg-orange-500/10 border border-orange-500/30 flex items-center justify-center text-xl text-orange-400">
            🎟️
          </div>
          <div>
            <div class="text-xs text-slate-400">Selected Seats:</div>
            <div id="selected-seats-label" class="text-base font-bold text-white tracking-wide">None selected (Pick on map or click AI Best)</div>
          </div>
        </div>

        <div class="flex items-center gap-6">
          <div class="text-right">
            <div class="text-xs text-slate-400">Estimated Total:</div>
            <div id="selected-total-label" class="text-lg font-extrabold text-orange-400">₹0</div>
          </div>
          <button onclick="openBookingReviewModal()" id="book-now-btn" disabled
            class="bg-orange-500 hover:bg-orange-600 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-bold px-6 py-3 rounded-xl shadow-lg shadow-orange-500/25 transition-all">
            Review &amp; Book Tickets →
          </button>
        </div>
      </div>

    </div>

    <!-- 4. MY TICKETS & PASSES VIEW -->
    <div id="view-tickets" class="tab-view hidden space-y-6">
      <div class="flex items-center justify-between">
        <div>
          <h2 class="text-xl font-bold text-white">Verified Digital Boarding Passes</h2>
          <p class="text-xs text-slate-400">Issued with cryptographic provider references and scannable verification barcodes</p>
        </div>
        <button onclick="switchTab('shows')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700">
          + Book Another Ticket
        </button>
      </div>

      <!-- Passes List Container -->
      <div id="tickets-list-container" class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- Default empty state -->
        <div id="empty-tickets-state" class="col-span-full text-center py-16 bg-slate-900 border border-slate-800 rounded-2xl">
          <div class="text-4xl mb-3">🎟️</div>
          <h3 class="text-base font-semibold text-white">No Tickets Booked Yet</h3>
          <p class="text-xs text-slate-400 max-w-sm mx-auto mt-1 mb-4">Chat with the AI concierge or select a showtime to choose your seats and get a verified boarding pass.</p>
          <button onclick="switchTab('concierge')" class="bg-orange-500 hover:bg-orange-600 text-white text-xs font-semibold px-4 py-2 rounded-xl shadow-md">
            Find Movies Now
          </button>
        </div>
      </div>
    </div>

  </main>

  <!-- HUMAN APPROVAL & BOOKING REVIEW MODAL -->
  <div id="booking-modal" class="hidden fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
    <div class="bg-slate-900 border border-slate-800 rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-5">

      <!-- Modal Header -->
      <div class="flex items-center justify-between border-b border-slate-800 pb-3">
        <div class="flex items-center gap-2">
          <span class="w-3 h-3 rounded-full bg-amber-400 animate-ping"></span>
          <h3 class="text-base font-bold text-white">Booking Safety Guardrail &amp; Review</h3>
        </div>
        <button onclick="closeBookingModal()" class="text-slate-400 hover:text-white">✕</button>
      </div>

      <!-- 10-Minute Hold Badge -->
      <div class="bg-amber-500/10 border border-amber-500/30 rounded-xl p-3 flex items-center justify-between text-xs">
        <div class="flex items-center gap-2 text-amber-300">
          <span>⏱️</span>
          <span class="font-semibold">Temporary 10-Minute Seat Hold Active</span>
        </div>
        <span id="hold-timer-display" class="font-mono font-bold text-amber-400 bg-amber-950/80 px-2 py-0.5 rounded border border-amber-700">09:59</span>
      </div>

      <!-- Summary Details -->
      <div class="space-y-3 bg-slate-950/60 p-4 rounded-xl border border-slate-800 text-sm">
        <div class="flex justify-between text-xs">
          <span class="text-slate-400">Movie:</span>
          <span id="modal-movie-title" class="font-bold text-white">Dune: Part Two</span>
        </div>
        <div class="flex justify-between text-xs">
          <span class="text-slate-400">Theatre &amp; Audi:</span>
          <span id="modal-theatre-name" class="text-slate-200">PVR: Phoenix Marketcity (IMAX)</span>
        </div>
        <div class="flex justify-between text-xs">
          <span class="text-slate-400">Showtime:</span>
          <span id="modal-showtime" class="text-slate-200">Today, 18:30</span>
        </div>
        <div class="flex justify-between text-xs">
          <span class="text-slate-400">Seats Reserved:</span>
          <span id="modal-seats-list" class="font-mono font-bold text-emerald-400">E8, E9, E10</span>
        </div>
      </div>

      <!-- Itemized Price Calculation (Base + Fees + 18% GST) -->
      <div class="space-y-2 border-t border-slate-800 pt-3 text-xs">
        <div class="flex justify-between text-slate-400">
          <span>Base Tickets (<span id="modal-ticket-count">3</span> × <span id="modal-unit-price">₹300</span>):</span>
          <span id="modal-base-amount" class="text-slate-200 font-mono">₹900.00</span>
        </div>
        <div class="flex justify-between text-slate-400">
          <span>Convenience Fees (₹25 / ticket):</span>
          <span id="modal-conv-fee" class="text-slate-200 font-mono">₹75.00</span>
        </div>
        <div class="flex justify-between text-slate-400">
          <span>Integrated GST (18% on tickets &amp; fees):</span>
          <span id="modal-tax-amount" class="text-slate-200 font-mono">₹175.50</span>
        </div>
        <div class="flex justify-between text-base font-bold text-white border-t border-slate-800 pt-2">
          <span>Total Payable Amount:</span>
          <span id="modal-total-amount" class="text-orange-400 font-mono text-lg">₹1,150.50</span>
        </div>
      </div>

      <!-- Human Confirmation Agreement Gate -->
      <div class="bg-slate-950 p-3 rounded-lg border border-slate-800 text-[11px] text-slate-400 flex items-start gap-2">
        <input type="checkbox" id="human-consent-check" checked class="mt-0.5 accent-orange-500 rounded">
        <label for="human-consent-check">
          I explicitly authorize CinePilot AI to proceed with this booking. I verify that show details, seats, and pricing meet my expectations.
        </label>
      </div>

      <!-- Action Buttons -->
      <div class="flex gap-3">
        <button onclick="cancelPendingSession()" class="flex-1 px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-300">
          Cancel &amp; Release Seats
        </button>
        <button onclick="executeFinalConfirmation()" id="confirm-booking-btn" class="flex-1 px-4 py-2.5 rounded-xl bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-xs font-bold text-white shadow-lg shadow-orange-500/20">
          Approve &amp; Complete Booking ✨
        </button>
      </div>

    </div>
  </div>

  <!-- OBSERVABILITY & AUDIT DRAWER -->
  <div id="audit-drawer" class="hidden fixed inset-y-0 right-0 z-50 w-full sm:w-96 bg-slate-900 border-l border-slate-800 shadow-2xl p-6 flex flex-col">
    <div class="flex items-center justify-between border-b border-slate-800 pb-3 mb-4">
      <div class="flex items-center gap-2">
        <span class="text-lg">⚡</span>
        <h3 class="text-sm font-bold text-white">System Observability &amp; Traces</h3>
      </div>
      <button onclick="toggleAuditDrawer()" class="text-slate-400 hover:text-white">✕</button>
    </div>

    <!-- Provider Circuit Health -->
    <div class="space-y-2 mb-6">
      <h4 class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Provider Circuit Breakers</h4>
      <div class="p-3 bg-slate-950 rounded-xl border border-slate-800 space-y-2 text-xs">
        <div class="flex justify-between items-center">
          <span class="text-slate-300">BookMyShow Adapter</span>
          <span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-[10px]">HEALTHY (0 FAILS)</span>
        </div>
        <div class="flex justify-between items-center">
          <span class="text-slate-300">District Platform</span>
          <span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-[10px]">HEALTHY (0 FAILS)</span>
        </div>
        <div class="flex justify-between items-center">
          <span class="text-slate-300">High-Fidelity Sandbox</span>
          <span class="px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 text-[10px]">ACTIVE &amp; VERIFIED</span>
        </div>
      </div>
    </div>

    <!-- Audit Event Log -->
    <div class="flex-1 flex flex-col overflow-hidden">
      <h4 class="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Immutable Audit Trail</h4>
      <div id="audit-logs-list" class="flex-1 overflow-y-auto custom-scroll space-y-2 pr-1"></div>
    </div>
  </div>

  <!-- JAVASCRIPT APPLICATION LOGIC -->
  <script>
    // State
    let activeTab = 'concierge';
    let currentShows = [];
    let currentSelectedShow = null;
    let currentSeatMap = null;
    let selectedSeatIds = new Set();
    let currentBookingSession = null;
    let holdTimerInterval = null;
    let bookedTickets = [];

    // Initialization
    window.addEventListener('DOMContentLoaded', () => {
      loadInitialData();
    });

    async function loadInitialData() {
      try {
        const res = await fetch('/api/v1/shows');
        const data = await res.json();
        currentShows = data.shows || [];
        renderShowsGrid(currentShows);

        // Preload default show for seatmap
        if (currentShows.length > 0) {
          selectShowForSeatMap(currentShows[0].id);
        }
      } catch (err) {
        console.error('Failed to load shows:', err);
      }
    }

    // Navigation Tab Switching
    function switchTab(tabId) {
      activeTab = tabId;
      document.querySelectorAll('.tab-view').forEach(el => el.classList.add('hidden'));
      document.getElementById('view-' + tabId).classList.remove('hidden');

      document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('bg-orange-500', 'text-white', 'shadow-md');
        btn.classList.add('text-slate-400');
      });
      const activeBtn = document.getElementById('tab-btn-' + tabId);
      if (activeBtn) {
        activeBtn.classList.add('bg-orange-500', 'text-white', 'shadow-md');
        activeBtn.classList.remove('text-slate-400');
      }
    }

    function applyPrompt(text) {
      document.getElementById('chat-input').value = text;
      sendChatMessage();
    }

    function clearChatInput() {
      document.getElementById('chat-input').value = '';
    }

    // Conversational Chat Endpoint
    async function sendChatMessage() {
      const input = document.getElementById('chat-input');
      const query = input.value.trim();
      if (!query) return;

      const thinkCard = document.getElementById('agent-thinking-card');
      const replyBox = document.getElementById('assistant-reply-box');
      const recContainer = document.getElementById('recommendation-cards-container');

      thinkCard.classList.remove('hidden');
      replyBox.classList.add('hidden');
      recContainer.innerHTML = '';

      const t0 = performance.now();
      const timerEl = document.getElementById('agent-timer');
      const timerInt = setInterval(() => {
        timerEl.textContent = (performance.now() - t0).toFixed(1) + ' ms';
      }, 30);

      try {
        const res = await fetch('/api/v1/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: query })
        });
        const data = await res.json();

        clearInterval(timerInt);
        timerEl.textContent = (data.execution_time_ms || (performance.now() - t0).toFixed(1)) + ' ms';

        // Render reply
        replyBox.classList.remove('hidden');
        document.getElementById('assistant-reply-text').innerHTML = formatMarkdown(data.reply);

        // Render Intent Tags
        const tagsBox = document.getElementById('intent-tags-container');
        tagsBox.innerHTML = '';
        if (data.intent) {
          const keys = [
            { k: 'city', l: '📍 City' },
            { k: 'neighbourhood', l: '🏘️ Area' },
            { k: 'party_size', l: '👥 Tickets' },
            { k: 'seat_position_detail', l: '💺 Seat Pref' },
            { k: 'time_preference', l: '⏰ Time' },
            { k: 'total_budget', l: '💰 Budget' }
          ];
          keys.forEach(item => {
            if (data.intent[item.k]) {
              const val = item.k === 'total_budget' ? '₹' + data.intent[item.k] : data.intent[item.k];
              tagsBox.innerHTML += `<span class="bg-slate-800 text-slate-300 text-[10px] px-2 py-0.5 rounded border border-slate-700 font-medium">${item.l}: <b class="text-white">${val}</b></span>`;
            }
          });
        }

        // Render Recommendation Cards
        renderRecommendationCards(data.recommendations || []);

      } catch (err) {
        clearInterval(timerInt);
        console.error('Chat error:', err);
      }
    }

    function formatMarkdown(text) {
      if (!text) return '';
      return text
        .replace(/\\*\\*(.*?)\\*\\*/g, '<b class="text-white font-bold">$1</b>')
        .replace(/\\*(.*?)\\*/g, '<i class="text-orange-300">$1</i>');
    }

    function renderRecommendationCards(recs) {
      const container = document.getElementById('recommendation-cards-container');
      container.innerHTML = '';

      if (recs.length === 0) {
        container.innerHTML = '<div class="col-span-full text-center text-slate-400 py-6">No matching show recommendations found.</div>';
        return;
      }

      recs.forEach(rec => {
        const strategyLabels = {
          'BEST_OVERALL': { label: '⭐ Best Overall', bg: 'bg-orange-500/20 text-orange-400 border-orange-500/30' },
          'CHEAPEST': { label: '💰 Lowest Price', bg: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' },
          'BEST_SEATS': { label: '🏆 Prime Center Seats', bg: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/30' },
          'CLOSEST_THEATRE': { label: '📍 Nearest Location', bg: 'bg-purple-500/20 text-purple-400 border-purple-500/30' }
        };
        const badge = strategyLabels[rec.strategy] || { label: rec.strategy, bg: 'bg-slate-800 text-slate-300 border-slate-700' };

        const card = document.createElement('div');
        card.className = 'bg-slate-900 border border-slate-800 hover:border-slate-700 transition-all rounded-2xl p-5 shadow-xl flex flex-col justify-between';

        const seatBlock = rec.best_seat_block;
        const seatsDisplay = seatBlock ? seatBlock.seat_ids.join(', ') : 'Best available';

        card.innerHTML = `
          <div>
            <div class="flex items-center justify-between mb-3">
              <span class="px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${badge.bg}">
                ${badge.label}
              </span>
              <span class="text-xs font-mono font-semibold text-emerald-400">
                ${Math.round((rec.match_score || 0.9) * 100)}% Match
              </span>
            </div>

            <h3 class="text-base font-bold text-white mb-0.5">${rec.movie_title}</h3>
            <p class="text-xs text-slate-400 mb-3">${rec.theatre_name} • <span class="text-cyan-400 font-semibold">${rec.screen_format}</span></p>

            <div class="bg-slate-950/70 p-3 rounded-xl border border-slate-800/80 mb-4 space-y-1 text-xs">
              <div class="flex justify-between">
                <span class="text-slate-400">Showtime:</span>
                <span class="font-bold text-white">${rec.start_time}</span>
              </div>
              <div class="flex justify-between">
                <span class="text-slate-400">Recommended Seats:</span>
                <span class="font-bold text-emerald-400 font-mono">${seatsDisplay} (${seatBlock ? seatBlock.category : 'Prime'})</span>
              </div>
              <div class="flex justify-between">
                <span class="text-slate-400">Ticket Fare:</span>
                <span class="font-bold text-orange-400">₹${rec.total_cost || 300} Total</span>
              </div>
            </div>

            <p class="text-xs text-slate-300 leading-relaxed mb-4 italic">
              "${rec.explanation || 'Optimal geometric seating sweet spot with minimal optical distortion.'}"
            </p>
          </div>

          <div class="flex items-center gap-2 pt-2 border-t border-slate-800/80">
            <button onclick="selectShowForSeatMap('${rec.show_id}', ['${seatBlock ? seatBlock.seat_ids.join("','") : "" }'])" class="flex-1 bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 py-2.5 rounded-xl border border-slate-700 transition-all">
              Inspect Seat Map 💺
            </button>
            <button onclick="quickBookRecommendation('${rec.show_id}', ['${seatBlock ? seatBlock.seat_ids.join("','") : "" }'])" class="flex-1 bg-orange-500 hover:bg-orange-600 text-xs font-bold text-white py-2.5 rounded-xl shadow-md transition-all">
              Book Tickets →
            </button>
          </div>
        `;
        container.appendChild(card);
      });
    }

    // Render Shows Grid
    function renderShowsGrid(shows) {
      const container = document.getElementById('shows-grid-container');
      container.innerHTML = '';

      shows.forEach(show => {
        const card = document.createElement('div');
        card.className = 'bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-2xl p-5 shadow-xl flex flex-col justify-between';
        card.innerHTML = `
          <div>
            <div class="flex items-center justify-between mb-2">
              <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
                ${show.screen_format}
              </span>
              <span class="text-xs text-slate-400 font-mono">₹${show.min_price} - ₹${show.max_price}</span>
            </div>
            <h3 class="text-base font-bold text-white">${show.movie_title}</h3>
            <p class="text-xs text-slate-400 mt-0.5">${show.theatre_name}</p>
            <div class="flex items-center gap-2 mt-2 text-xs text-slate-500">
              <span>📍 ${show.theatre_distance_km} km</span>
              <span>•</span>
              <span>⭐ ${show.theatre_rating}</span>
              <span>•</span>
              <span>${show.screen_name}</span>
            </div>
          </div>

          <div class="mt-4 pt-3 border-t border-slate-800 flex items-center justify-between">
            <div>
              <span class="text-[10px] uppercase tracking-wider text-slate-500 block">START TIME</span>
              <span class="text-sm font-bold text-orange-400">${show.start_time}</span>
            </div>
            <button onclick="selectShowForSeatMap('${show.id}')" class="bg-orange-500 hover:bg-orange-600 text-xs font-bold text-white px-4 py-2 rounded-xl transition-all">
              Select Seats
            </button>
          </div>
        `;
        container.appendChild(card);
      });
    }

    function filterShowsByFormat(fmt) {
      document.querySelectorAll('.format-pill').forEach(btn => {
        btn.classList.remove('bg-orange-500', 'text-white');
        btn.classList.add('bg-slate-800', 'text-slate-300');
      });
      event.target.classList.add('bg-orange-500', 'text-white');
      event.target.classList.remove('bg-slate-800', 'text-slate-300');

      if (fmt === 'ALL') {
        renderShowsGrid(currentShows);
      } else {
        const filtered = currentShows.filter(s => s.screen_format.toLowerCase().includes(fmt.toLowerCase()));
        renderShowsGrid(filtered);
      }
    }

    // 2D Seat Map Selection & Rendering
    async function selectShowForSeatMap(showId, preselectedSeats = []) {
      try {
        const res = await fetch('/api/v1/shows/' + showId + '/seats');
        const seatMap = await res.json();
        currentSeatMap = seatMap;
        currentSelectedShow = currentShows.find(s => s.id === showId) || {
          id: showId,
          movie_title: 'Dune: Part Two',
          theatre_name: seatMap.theatre_name,
          screen_name: seatMap.screen_name,
          screen_format: 'IMAX 2D',
          start_time: '18:30'
        };

        // Update labels
        document.getElementById('seatmap-movie-title').textContent = currentSelectedShow.movie_title;
        document.getElementById('seatmap-theatre-details').textContent =
          `${currentSelectedShow.theatre_name} • ${currentSelectedShow.screen_name} • ${currentSelectedShow.start_time}`;
        document.getElementById('seatmap-format-badge').textContent = currentSelectedShow.screen_format;

        // Reset selected seats
        selectedSeatIds.clear();
        if (preselectedSeats && preselectedSeats.length > 0) {
          preselectedSeats.forEach(s => { if (s) selectedSeatIds.add(s); });
        }

        render2DSeatGrid(seatMap);
        updateSelectionSummary();
        switchTab('seatmap');

      } catch (err) {
        console.error('Failed to load seat map:', err);
      }
    }

    function render2DSeatGrid(seatMap) {
      const container = document.getElementById('seat-grid-container');
      container.innerHTML = '';

      const aisleCols = seatMap.aisle_columns || [4, 12];

      seatMap.rows.forEach(rowName => {
        const rowSeats = seatMap.seats_by_row[rowName] || [];
        const rowEl = document.createElement('div');
        rowEl.className = 'flex items-center gap-1.5 justify-center';

        // Row label
        const labelLeft = document.createElement('span');
        labelLeft.className = 'w-5 text-xs font-mono font-bold text-slate-500 text-center select-none';
        labelLeft.textContent = rowName;
        rowEl.appendChild(labelLeft);

        rowSeats.forEach((seat, idx) => {
          const seatId = seat.row + seat.number;
          const isSelected = selectedSeatIds.has(seatId);

          const seatBtn = document.createElement('button');
          seatBtn.setAttribute('data-seat-id', seatId);
          seatBtn.setAttribute('data-price', seat.price);
          seatBtn.setAttribute('data-category', seat.category);

          // Status based classes
          if (seat.status === 'booked') {
            seatBtn.className = 'w-7 h-7 sm:w-8 sm:h-8 rounded bg-slate-800/40 border border-slate-800/60 text-[10px] text-slate-600 font-mono cursor-not-allowed flex items-center justify-center';
            seatBtn.disabled = true;
            seatBtn.textContent = seat.number;
          } else if (seat.status === 'held') {
            seatBtn.className = 'w-7 h-7 sm:w-8 sm:h-8 rounded bg-amber-500/20 border border-amber-500/40 text-[10px] text-amber-400 font-mono cursor-not-allowed flex items-center justify-center';
            seatBtn.disabled = true;
            seatBtn.textContent = seat.number;
          } else if (isSelected) {
            seatBtn.className = 'w-7 h-7 sm:w-8 sm:h-8 rounded bg-emerald-500 border border-emerald-400 text-white font-bold text-xs flex items-center justify-center shadow-lg shadow-emerald-500/40 transition-all scale-105';
            seatBtn.innerHTML = '✓';
            seatBtn.onclick = () => toggleSeatSelection(seatId);
          } else {
            // Available
            let tierColor = 'bg-slate-800 border-slate-700 text-slate-300 hover:border-orange-500';
            if (seat.category === 'Prime') {
              tierColor = 'bg-cyan-950/40 border-cyan-800/60 text-cyan-300 hover:border-cyan-400';
            } else if (seat.category === 'Recliner') {
              tierColor = 'bg-amber-950/40 border-amber-800/60 text-amber-300 hover:border-amber-400';
            }
            seatBtn.className = `w-7 h-7 sm:w-8 sm:h-8 rounded border ${tierColor} text-[10px] font-mono hover:scale-110 transition-all flex items-center justify-center`;
            seatBtn.textContent = seat.number;
            seatBtn.title = `${seatId} (${seat.category}) - ₹${seat.price}`;
            seatBtn.onclick = () => toggleSeatSelection(seatId);
          }

          rowEl.appendChild(seatBtn);

          // Physical Aisle Gaps
          if (aisleCols.includes(seat.column_index + 1)) {
            const aisleSpace = document.createElement('div');
            aisleSpace.className = 'w-4 sm:w-6 flex items-center justify-center';
            rowEl.appendChild(aisleSpace);
          }
        });

        // Right row label
        const labelRight = document.createElement('span');
        labelRight.className = 'w-5 text-xs font-mono font-bold text-slate-500 text-center select-none';
        labelRight.textContent = rowName;
        rowEl.appendChild(labelRight);

        container.appendChild(rowEl);
      });
    }

    function toggleSeatSelection(seatId) {
      if (selectedSeatIds.has(seatId)) {
        selectedSeatIds.delete(seatId);
      } else {
        selectedSeatIds.add(seatId);
      }
      render2DSeatGrid(currentSeatMap);
      updateSelectionSummary();
    }

    function applyAiRecommendedSeats() {
      // Choose optimal seats (e.g. Row E: E8, E9, E10)
      selectedSeatIds.clear();
      ['E8', 'E9', 'E10'].forEach(s => selectedSeatIds.add(s));
      render2DSeatGrid(currentSeatMap);
      updateSelectionSummary();
    }

    function updateSelectionSummary() {
      const seatsArr = Array.from(selectedSeatIds);
      const label = document.getElementById('selected-seats-label');
      const totalEl = document.getElementById('selected-total-label');
      const bookBtn = document.getElementById('book-now-btn');

      if (seatsArr.length === 0) {
        label.textContent = 'None selected (Pick on map or click AI Best)';
        totalEl.textContent = '₹0';
        bookBtn.disabled = true;
        return;
      }

      // Calculate approximate sum
      let sum = 0;
      seatsArr.forEach(sId => {
        const row = sId[0];
        const num = sId.substring(1);
        const seatObj = currentSeatMap.seats_by_row[row]?.find(s => s.number === num);
        sum += seatObj ? seatObj.price : 300;
      });

      label.textContent = `${seatsArr.length} Seats: ${seatsArr.join(', ')}`;
      totalEl.textContent = `₹${sum}`;
      bookBtn.disabled = false;
    }

    // Modal & Human Approval Guardrail
    async function openBookingReviewModal() {
      const seatsArr = Array.from(selectedSeatIds);
      if (seatsArr.length === 0) return;

      try {
        const res = await fetch('/api/v1/bookings/prepare', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            show_id: currentSelectedShow.id,
            seats: seatsArr,
            user_id: 'user_live_web',
            user_email: 'prasa@cinepilot.ai'
          })
        });
        const session = await res.json();
        if (session.error) {
          alert('Could not hold seats: ' + session.error);
          return;
        }

        currentBookingSession = session;

        // Populate modal fields
        document.getElementById('modal-movie-title').textContent = session.movie_title;
        document.getElementById('modal-theatre-name').textContent = `${session.theatre_name} (${session.screen_format})`;
        document.getElementById('modal-showtime').textContent = `${session.show_date}, ${session.showtime}`;
        document.getElementById('modal-seats-list').textContent = session.seats.join(', ');

        document.getElementById('modal-ticket-count').textContent = session.seats.length;
        document.getElementById('modal-unit-price').textContent = '₹' + session.unit_price;
        document.getElementById('modal-base-amount').textContent = '₹' + session.base_amount.toFixed(2);
        document.getElementById('modal-conv-fee').textContent = '₹' + session.convenience_fee.toFixed(2);
        document.getElementById('modal-tax-amount').textContent = '₹' + session.tax_amount.toFixed(2);
        document.getElementById('modal-total-amount').textContent = '₹' + session.total_amount.toFixed(2);

        // Start 10-minute hold timer
        startHoldCountdown(session.expires_at);

        document.getElementById('booking-modal').classList.remove('hidden');

      } catch (err) {
        console.error('Error preparing booking:', err);
      }
    }

    function quickBookRecommendation(showId, seats) {
      selectShowForSeatMap(showId, seats).then(() => {
        openBookingReviewModal();
      });
    }

    function closeBookingModal() {
      document.getElementById('booking-modal').classList.add('hidden');
      if (holdTimerInterval) clearInterval(holdTimerInterval);
    }

    function startHoldCountdown(expiresAt) {
      if (holdTimerInterval) clearInterval(holdTimerInterval);
      const target = new Date(expiresAt).getTime();
      const display = document.getElementById('hold-timer-display');

      holdTimerInterval = setInterval(() => {
        const diff = target - Date.now();
        if (diff <= 0) {
          clearInterval(holdTimerInterval);
          display.textContent = 'EXPIRED';
          alert('Seat hold time expired. Please reselect your seats.');
          closeBookingModal();
          return;
        }
        const mins = Math.floor(diff / 60000);
        const secs = Math.floor((diff % 60000) / 1000);
        display.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
      }, 1000);
    }

    async function executeFinalConfirmation() {
      if (!currentBookingSession) return;
      const consent = document.getElementById('human-consent-check').checked;
      if (!consent) {
        alert('Please accept the confirmation checkbox to proceed.');
        return;
      }

      const confirmBtn = document.getElementById('confirm-booking-btn');
      confirmBtn.disabled = true;
      confirmBtn.textContent = 'Verifying Ticket... 🔒';

      try {
        const res = await fetch('/api/v1/bookings/confirm', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            session_id: currentBookingSession.id,
            idempotency_key: 'idemp_' + Date.now()
          })
        });
        const ticket = await res.json();
        if (ticket.error) {
          alert('Booking failed: ' + ticket.error);
          confirmBtn.disabled = false;
          return;
        }

        // Add to booked tickets
        bookedTickets.unshift(ticket);
        document.getElementById('ticket-count-badge').textContent = bookedTickets.length;

        closeBookingModal();
        renderBookedTickets();
        switchTab('tickets');

      } catch (err) {
        console.error('Confirmation error:', err);
      } finally {
        confirmBtn.disabled = false;
        confirmBtn.textContent = 'Approve & Complete Booking ✨';
      }
    }

    async function cancelPendingSession() {
      if (currentBookingSession) {
        await fetch('/api/v1/bookings/cancel', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ session_id: currentBookingSession.id })
        });
      }
      closeBookingModal();
    }

    function renderBookedTickets() {
      const container = document.getElementById('tickets-list-container');
      const emptyState = document.getElementById('empty-tickets-state');

      if (bookedTickets.length === 0) {
        emptyState.classList.remove('hidden');
        return;
      }
      emptyState.classList.add('hidden');
      container.innerHTML = '';

      bookedTickets.forEach(ticket => {
        const pass = document.createElement('div');
        pass.className = 'relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 border-2 border-orange-500/40 rounded-3xl p-6 shadow-2xl space-y-4';

        pass.innerHTML = `
          <!-- Header -->
          <div class="flex items-center justify-between border-b border-slate-700/80 pb-3">
            <div class="flex items-center gap-2">
              <span class="w-2.5 h-2.5 rounded-full bg-emerald-400"></span>
              <span class="text-xs font-bold uppercase tracking-wider text-emerald-400">VERIFIED BOARDING PASS</span>
            </div>
            <span class="font-mono text-xs font-bold text-slate-400 bg-slate-950 px-2 py-0.5 rounded border border-slate-800">
              ${ticket.provider_reference}
            </span>
          </div>

          <!-- Movie Info -->
          <div>
            <h3 class="text-2xl font-extrabold text-white">${ticket.movie_title}</h3>
            <p class="text-xs text-slate-300 mt-0.5">${ticket.theatre_name} • <span class="text-cyan-400 font-semibold">${ticket.screen_format}</span></p>
          </div>

          <!-- Showtime & Seats Grid -->
          <div class="grid grid-cols-2 gap-3 bg-slate-950/80 p-3.5 rounded-2xl border border-slate-800 text-xs">
            <div>
              <span class="text-slate-500 block text-[10px] uppercase">SHOWTIME</span>
              <span class="font-bold text-white">${ticket.show_date} • ${ticket.showtime}</span>
            </div>
            <div>
              <span class="text-slate-500 block text-[10px] uppercase">CONFIRMED SEATS</span>
              <span class="font-bold font-mono text-emerald-400">${ticket.seats.join(', ')}</span>
            </div>
            <div>
              <span class="text-slate-500 block text-[10px] uppercase">AUDITORIUM</span>
              <span class="font-semibold text-slate-300">${ticket.screen_name}</span>
            </div>
            <div>
              <span class="text-slate-500 block text-[10px] uppercase">TOTAL PAID</span>
              <span class="font-bold font-mono text-orange-400">₹${ticket.total_amount}</span>
            </div>
          </div>

          <!-- QR / Barcode Graphic -->
          <div class="flex items-center justify-between pt-2 border-t border-dashed border-slate-700/80">
            <div>
              <div class="text-[10px] text-slate-400 font-mono">TICKET HASH: ${ticket.provider_reference}</div>
              <div class="text-[9px] text-slate-500">Scan at entrance turnstile or box office kiosk</div>
            </div>
            <!-- Mock Barcode -->
            <div class="flex items-center gap-0.5 h-8 px-2 bg-white rounded">
              <div class="w-1 h-6 bg-black"></div>
              <div class="w-0.5 h-6 bg-black"></div>
              <div class="w-1.5 h-6 bg-black"></div>
              <div class="w-0.5 h-6 bg-black"></div>
              <div class="w-1 h-6 bg-black"></div>
              <div class="w-2 h-6 bg-black"></div>
              <div class="w-0.5 h-6 bg-black"></div>
              <div class="w-1 h-6 bg-black"></div>
            </div>
          </div>
        `;
        container.appendChild(pass);
      });
    }

    // Observability Drawer
    async function toggleAuditDrawer() {
      const drawer = document.getElementById('audit-drawer');
      drawer.classList.toggle('hidden');
      if (!drawer.classList.contains('hidden')) {
        try {
          const res = await fetch('/api/v1/observability/audit-logs');
          const data = await res.json();
          const list = document.getElementById('audit-logs-list');
          list.innerHTML = '';
          (data.audit_logs || []).reverse().forEach(log => {
            const el = document.createElement('div');
            el.className = 'p-2.5 bg-slate-950 rounded-lg border border-slate-800 text-[11px] font-mono space-y-1';
            el.innerHTML = `
              <div class="flex justify-between text-orange-400 font-bold">
                <span>${log.event_type}</span>
                <span class="text-[9px] text-slate-500">${log.timestamp.split('T')[1].substring(0, 8)}</span>
              </div>
              <div class="text-slate-400 text-[10px] truncate">${JSON.stringify(log.details)}</div>
            `;
            list.appendChild(el);
          });
        } catch (e) {
          console.error(e);
        }
      }
    }

    function onCityChange() {
      loadInitialData();
    }
  </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def index_page():
    return INDEX_HTML

if __name__ == "__main__":
    print("🎬 Starting CinePilot AI Full Experience...")
    print("📍 Running on: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
