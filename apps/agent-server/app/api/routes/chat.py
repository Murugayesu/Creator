"""
Creator Agent Server — Chat API Route.

SSE-streaming endpoint for real-time agent communication.
This is the primary interface between the bots and the Commander Agent.
"""

from __future__ import annotations

import json
from collections import OrderedDict
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage
from sse_starlette.sse import EventSourceResponse

from app.agents.commander import create_commander
from app.core.logging import get_logger
from app.schemas.api import ChatMessage

logger = get_logger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

# Bounded cache of commander instances per product (LRU, max 50)
_MAX_COMMANDERS = 50
_commanders: OrderedDict[str, object] = OrderedDict()
_initialized_threads: set[str] = set()

# Default initial state for the first invocation of a product thread
_INITIAL_STATE = {
    "product_id": "",
    "product_name": "",
    "current_stage": "intake",
    "user_intent": None,
    "validation_report": None,
    "design_spec": None,
    "product_plan": None,
    "agent_outputs": [],
    "generated_files": [],
    "pending_approval": False,
    "approved": None,
    "deployment_url": None,
    "memory_context": [],
    "error": None,
    "preferred_model": None,
}


def _get_commander(product_id: str) -> object:
    """Get or create a Commander Agent instance for a product (LRU bounded)."""
    if product_id in _commanders:
        _commanders.move_to_end(product_id)
        return _commanders[product_id]

    # Evict oldest if at capacity
    if len(_commanders) >= _MAX_COMMANDERS:
        evicted_id, _ = _commanders.popitem(last=False)
        _initialized_threads.discard(evicted_id)

    _commanders[product_id] = create_commander()
    return _commanders[product_id]


def _build_invoke_input(product_id: str, message: str, intent: str | None = None) -> dict:
    """
    Build the correct input for commander.ainvoke().

    First invocation: pass full initial state + message.
    Subsequent invocations: pass ONLY the new message and optional intent.
    """
    base: dict = {"messages": [HumanMessage(content=message)]}
    if intent:
        base["user_intent"] = intent

    if product_id not in _initialized_threads:
        # First message for this product — provide full initial state
        _initialized_threads.add(product_id)
        return {**_INITIAL_STATE, **base, "product_id": product_id}

    # Subsequent messages — only pass the delta
    return base


async def _stream_agent_response(
    product_id: str,
    message: str,
    intent: str | None = None,
) -> AsyncGenerator[dict, None]:
    """
    Stream the Commander Agent's response as SSE events.

    Events:
    - status: Agent status updates (thinking, routing, etc.)
    - message: Text content chunks
    - choices: Interactive choices for the user
    - stage: Current pipeline stage update
    - mockups: Generated mockup URLs
    - done: Stream complete
    - error: Error occurred
    """
    commander = _get_commander(product_id)
    config = {"configurable": {"thread_id": product_id}}

    try:
        yield {
            "event": "status",
            "data": json.dumps({"status": "thinking", "agent": "commander"}),
        }

        # Invoke the Commander graph
        invoke_input = _build_invoke_input(product_id, message, intent)
        result = await commander.ainvoke(invoke_input, config=config)

        stage = result.get("current_stage", "unknown")

        # Emit stage update
        yield {
            "event": "stage",
            "data": json.dumps({"stage": stage, "product_name": result.get("product_name", "")}),
        }

        # Extract the last AI message
        messages = result.get("messages", [])
        if messages:
            last_ai_msg = None
            for msg in reversed(messages):
                if msg.type == "ai":
                    last_ai_msg = msg
                    break

            if last_ai_msg:
                yield {
                    "event": "message",
                    "data": json.dumps({
                        "role": "commander",
                        "content": last_ai_msg.content,
                        "stage": stage,
                    }),
                }

        # Emit mockup URLs if design just completed
        design_spec = result.get("design_spec")
        if design_spec and design_spec.get("mockup_urls"):
            yield {
                "event": "mockups",
                "data": json.dumps({
                    "urls": design_spec["mockup_urls"],
                    "style": design_spec.get("style", ""),
                    "revision": design_spec.get("revision_count", 0),
                }),
            }

        # Check if choices/approval needed
        if result.get("pending_approval"):
            yield {
                "event": "choices",
                "data": json.dumps({
                    "stage": stage,
                    "pending": True,
                }),
            }

        yield {
            "event": "done",
            "data": json.dumps({
                "stage": stage,
                "product_id": product_id,
                "product_name": result.get("product_name", ""),
            }),
        }

    except Exception as e:
        logger.error("chat.stream.error", product_id=product_id, error=str(e))
        yield {
            "event": "error",
            "data": json.dumps({"error": str(e)}),
        }


@router.post(
    "/stream",
    summary="Send a message and stream the agent's response",
)
async def stream_chat(payload: ChatMessage):
    """
    Send a message to the Commander Agent and receive a streaming response.

    Uses Server-Sent Events (SSE) for real-time updates.
    Events: status, message, stage, mockups, choices, done, error.
    """
    product_id = str(payload.product_id)
    intent = getattr(payload, "intent", None)

    return EventSourceResponse(
        _stream_agent_response(product_id, payload.content, intent),
        media_type="text/event-stream",
    )


@router.post(
    "/message",
    summary="Send a message and get a synchronous response",
)
async def send_message(payload: ChatMessage) -> dict:
    """
    Send a message to the Commander Agent and get a complete response.

    Use this for simple interactions where streaming isn't needed.
    """
    product_id = str(payload.product_id)
    intent = getattr(payload, "intent", None)
    commander = _get_commander(product_id)
    config = {"configurable": {"thread_id": product_id}}

    try:
        invoke_input = _build_invoke_input(product_id, payload.content, intent)
        result = await commander.ainvoke(invoke_input, config=config)

        messages = result.get("messages", [])
        last_content = ""
        for msg in reversed(messages):
            if msg.type == "ai":
                last_content = msg.content
                break

        response: dict = {
            "response": last_content,
            "stage": result.get("current_stage"),
            "pending_approval": result.get("pending_approval", False),
            "product_id": product_id,
            "product_name": result.get("product_name", ""),
        }

        # Include mockups if present
        design_spec = result.get("design_spec")
        if design_spec and design_spec.get("mockup_urls"):
            response["mockup_urls"] = design_spec["mockup_urls"]

        return response

    except Exception as e:
        logger.error("chat.message.error", product_id=product_id, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
