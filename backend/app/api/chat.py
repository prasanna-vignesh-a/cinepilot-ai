"""
Conversational Agent Endpoint for CinePilot AI.
"""

from fastapi import APIRouter, HTTPException
import uuid

from app.schemas.api import ChatRequest, ChatResponse, AgentStepTrace
from app.orchestration.graph import cinepilot_graph
from app.orchestration.state import CinePilotState
from app.repositories.store import store

router = APIRouter(tags=["Conversational Agent"])


@router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(req: ChatRequest):
    """
    Main entry point for conversational movie discovery, seat intelligence, and booking.
    Maintains conversation context and executes the LangGraph workflow.
    """
    conv_id = req.conversation_id or f"conv_{uuid.uuid4().hex[:10]}"

    # Retrieve past conversation history if available
    history = store.conversations.get(conv_id, [])
    history.append({"role": "user", "content": req.message})

    # Prepare initial graph state
    initial_state: CinePilotState = {
        "conversation_id": conv_id,
        "user_id": req.user_id or "user_default",
        "user_message": req.message,
        "messages": history,
        "extracted_preferences": {"city": req.city or "Bangalore"},
        "missing_fields": [],
        "agent_traces": []
    }

    try:
        final_state = await cinepilot_graph.execute(initial_state)

        # Append assistant reply to conversation history
        reply = final_state.get("final_reply", "I processed your request.")
        history.append({"role": "assistant", "content": reply})
        store.conversations[conv_id] = history

        traces = [
            AgentStepTrace(
                agent_name=t["agent_name"],
                action=t["action"],
                status=t["status"],
                duration_ms=t.get("duration_ms", 0.0),
                details=t.get("details")
            )
            for t in final_state.get("agent_traces", [])
        ]

        return ChatResponse(
            conversation_id=conv_id,
            reply=reply,
            intent=final_state.get("extracted_preferences"),
            missing_fields=final_state.get("missing_fields", []),
            movies=final_state.get("movies", []),
            showtimes=final_state.get("showtimes", []),
            seat_map=final_state.get("seat_map"),
            seat_recommendations=final_state.get("seat_recommendations", []),
            recommendations=final_state.get("recommendations", []),
            requires_approval=final_state.get("requires_approval", False),
            booking_session=final_state.get("booking_session"),
            confirmed_booking=final_state.get("confirmed_booking"),
            agent_traces=traces
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent workflow error: {str(e)}")
