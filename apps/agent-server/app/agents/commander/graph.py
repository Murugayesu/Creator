"""
Commander Agent — LangGraph Orchestration Graph.

The main pipeline: intake → validate → design → plan → build → QA → approve → deploy.

Key design decisions:
- Entry point is a DETERMINISTIC ROUTER, not LLM-based (prevents hallucinated routing)
- Each specialist node uses its own specialized prompt
- State transitions are explicit, not inferred
- Every approval gate pauses the graph (returns END) until user responds
- Design node generates actual mockup images via the mockup service
"""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from app.agents.commander.prompts import (
    COMMANDER_SYSTEM_PROMPT,
    DESIGN_PROMPT,
    DESIGN_REVISION_PROMPT,
    DESIGNER_SYSTEM_PROMPT,
    FOLLOWUP_PROMPT,
    INTAKE_PROMPT,
    PLANNING_PROMPT,
    VALIDATION_PROMPT,
    VALIDATOR_SYSTEM_PROMPT,
)
from app.agents.commander.state import CommanderState
from app.core.logging import get_logger
from app.llm import get_llm_provider

logger = get_logger(__name__)

# Maximum LLM call retries before giving up
_MAX_PARSE_RETRIES = 2


# ─── Helpers ──────────────────────────────────────────────────────


def _extract_context(state: CommanderState, max_messages: int = 8) -> str:
    """Build a context string from recent messages."""
    return "\n".join(
        f"{m.type}: {m.content}" for m in state["messages"][-max_messages:]
    )


def _safe_json_parse(text: str) -> dict:
    """Parse JSON from LLM response, handling markdown code fences."""
    text = text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last lines (```json and ```)
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


async def _llm_call(
    system: str,
    user: str,
    *,
    json_mode: bool = True,
    model: str | None = None,
) -> dict | str:
    """Make an LLM call and parse JSON response."""
    llm = get_llm_provider()
    response = await llm.complete(
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        json_mode=json_mode,
        model=model,
    )

    if json_mode:
        parsed = _safe_json_parse(response)
        if not parsed:
            # Retry without json_mode as fallback
            logger.warning("llm.json_parse_failed", response_preview=response[:200])
            return {"message": response, "error": "Failed to parse JSON from LLM"}
        return parsed

    return response


# ─── ENTRY: Deterministic Router ─────────────────────────────────


async def router_node(state: CommanderState) -> dict[str, Any]:
    """
    ENTRY POINT — Deterministic router that examines state and user intent
    to decide which node to run next.

    This does NOT use an LLM. It uses simple logic to make routing reliable.
    """
    stage = state.get("current_stage", "intake")
    intent = state.get("user_intent")
    last_msg = state["messages"][-1].content if state["messages"] else ""

    # Classify user intent if not already set
    if intent is None:
        intent = await _classify_intent(last_msg, stage)

    logger.info("router.decision", stage=stage, intent=intent)

    # ─── Route based on stage + intent ────────────────────────────

    # INTAKE: First-time idea or continuing intake conversation
    if stage == "intake":
        if intent in ("new_idea", "provide_feedback", "chat"):
            return {"current_stage": "intake", "user_intent": intent}
        if intent == "approve":
            return {"current_stage": "validating", "user_intent": intent}

    # VALIDATION REVIEW: User decides after seeing validation report
    elif stage == "validation_review":
        if intent == "approve":
            return {"current_stage": "designing", "user_intent": intent, "pending_approval": False}
        elif intent == "reject":
            return {
                "current_stage": "intake",
                "user_intent": intent,
                "pending_approval": False,
                "messages": [AIMessage(content="📦 Product archived. Send me a new idea anytime!")],
            }
        elif intent == "revise":
            return {"current_stage": "intake", "user_intent": intent, "pending_approval": False}

    # DESIGN REVIEW: User decides after seeing mockups
    elif stage in ("design_review", "design_iterating"):
        if intent == "approve":
            return {"current_stage": "planning", "user_intent": intent, "pending_approval": False}
        elif intent == "revise":
            return {"current_stage": "design_iterating", "user_intent": intent, "pending_approval": False}
        elif intent == "reject":
            return {"current_stage": "designing", "user_intent": intent, "pending_approval": False}

    # PLAN REVIEW: User decides after seeing tech stack options
    elif stage == "plan_review":
        if intent == "approve":
            return {"current_stage": "building", "user_intent": intent, "pending_approval": False}
        elif intent == "revise":
            return {"current_stage": "planning", "user_intent": intent, "pending_approval": False}

    # Default: stay in current stage, treat as chat
    return {"user_intent": intent or "chat"}


async def _classify_intent(message: str, stage: str) -> str:
    """
    Classify user intent using simple keyword matching first,
    falling back to LLM only for ambiguous messages.
    """
    msg_lower = message.lower().strip()

    # Direct keyword matching (fast, no LLM needed)
    approve_signals = {
        "yes", "approve", "approved", "go ahead", "proceed", "build it",
        "looks good", "lgtm", "perfect", "let's go", "do it", "start",
        "ship it", "next", "continue", "ok", "okay", "sure", "sounds good",
    }
    reject_signals = {
        "no", "skip", "archive", "reject", "cancel", "stop", "nevermind",
        "don't build", "not worth", "pass",
    }
    revise_signals = {
        "change", "tweak", "modify", "revise", "update", "different",
        "instead", "rather", "redo", "redesign", "pivot", "customize",
    }

    # Check for exact or partial matches
    for signal in approve_signals:
        if signal in msg_lower:
            return "approve"
    for signal in reject_signals:
        if signal in msg_lower:
            return "reject"
    for signal in revise_signals:
        if signal in msg_lower:
            return "revise"

    # If on intake and message is substantial, it's likely a new idea or feedback
    if stage == "intake" and len(msg_lower) > 20:
        return "new_idea"
    if stage in ("validation_review", "design_review", "plan_review"):
        return "provide_feedback"

    return "chat"


# ─── INTAKE NODE ─────────────────────────────────────────────────


async def intake_node(state: CommanderState) -> dict[str, Any]:
    """
    Understand the user's idea. Two modes:
    1. First time: analyze the idea, name it, extract features
    2. Follow-up: incorporate clarifications
    """
    last_message = state["messages"][-1].content if state["messages"] else ""
    product_name = state.get("product_name", "")

    if not product_name:
        # First time — analyze the idea
        result = await _llm_call(
            COMMANDER_SYSTEM_PROMPT,
            INTAKE_PROMPT.format(idea=last_message),
            model=state.get("preferred_model"),
        )

        if isinstance(result, str):
            return {"messages": [AIMessage(content=result)]}

        name = result.get("product_name", "Untitled Product")
        message = result.get("message", "I've analyzed your idea.")
        ready = result.get("ready_for_validation", False)

        response: dict[str, Any] = {
            "messages": [AIMessage(content=message)],
            "product_name": name,
        }

        if ready:
            response["current_stage"] = "validating"
        else:
            response["current_stage"] = "intake"

        return response
    else:
        # Follow-up — incorporate new info
        context = _extract_context(state)
        result = await _llm_call(
            COMMANDER_SYSTEM_PROMPT,
            FOLLOWUP_PROMPT.format(
                product_name=product_name,
                context=context,
                user_message=last_message,
            ),
            model=state.get("preferred_model"),
        )

        if isinstance(result, str):
            return {"messages": [AIMessage(content=result)]}

        message = result.get("message", "Got it, let me update the plan.")
        ready = result.get("ready_for_validation", False)

        response = {"messages": [AIMessage(content=message)]}
        if ready:
            response["current_stage"] = "validating"

        return response


# ─── VALIDATION NODE ─────────────────────────────────────────────


async def validate_node(state: CommanderState) -> dict[str, Any]:
    """
    Full market validation — competitor analysis, feasibility scoring,
    revenue potential estimation.
    """
    product_name = state.get("product_name", "Unknown Product")
    context = _extract_context(state)

    # Extract structured info from conversation for the validator
    features_str = ", ".join(state.get("product_plan", {}).get("features", []))
    if not features_str:
        features_str = "To be determined from idea description"

    result = await _llm_call(
        VALIDATOR_SYSTEM_PROMPT,
        VALIDATION_PROMPT.format(
            product_name=product_name,
            description=context,
            target_audience="Inferred from idea",
            features=features_str,
        ),
        model=state.get("preferred_model"),
    )

    if isinstance(result, str):
        return {
            "messages": [AIMessage(content=f"🔍 **Validation Report**\n\n{result}")],
            "current_stage": "validation_review",
            "pending_approval": True,
        }

    user_message = result.pop("user_message", json.dumps(result, indent=2))

    # Extract the validation report (everything except user_message)
    report = {
        k: v for k, v in result.items()
        if k not in ("user_message", "message", "error")
    }

    return {
        "messages": [AIMessage(content=f"🔍 **Validation Report**\n\n{user_message}")],
        "validation_report": report if report else None,
        "current_stage": "validation_review",
        "pending_approval": True,
    }


# ─── DESIGN NODE ─────────────────────────────────────────────────


async def design_node(state: CommanderState) -> dict[str, Any]:
    """
    Generate a full design specification with mockup-ready screen descriptions.
    This creates the spec that the mockup service will turn into actual images.
    """
    product_name = state.get("product_name", "Product")
    context = _extract_context(state)
    validation = state.get("validation_report", {})
    validation_summary = validation.get("reasoning", "No validation data yet")

    features_str = ", ".join(
        validation.get("gaps_found", []) or ["General SaaS features"]
    )

    result = await _llm_call(
        DESIGNER_SYSTEM_PROMPT,
        DESIGN_PROMPT.format(
            product_name=product_name,
            description=context,
            target_audience="From validation",
            features=features_str,
            validation_summary=validation_summary,
        ),
        model=state.get("preferred_model"),
    )

    if isinstance(result, str):
        return {
            "messages": [AIMessage(content=f"🎨 **Design Preview**\n\n{result}")],
            "current_stage": "design_review",
            "pending_approval": True,
        }

    user_message = result.pop("user_message", "Here's the design specification.")

    # Build design spec from result
    design_spec = {
        "style": result.get("style", "modern"),
        "color_scheme": result.get("color_scheme", {}),
        "screens": result.get("screens", []),
        "mockup_urls": [],
        "approved": False,
        "revision_count": 0,
        "feedback_history": [],
    }

    # Generate actual mockup images for each screen
    mockup_urls = await _generate_mockups(design_spec, product_name)
    design_spec["mockup_urls"] = mockup_urls

    # Build a rich response with mockup references
    response_parts = [f"🎨 **Design Preview — {product_name}**\n\n{user_message}"]
    if mockup_urls:
        response_parts.append("\n\n📐 **Generated Mockups:**")
        for i, url in enumerate(mockup_urls):
            screen_name = design_spec["screens"][i]["name"] if i < len(design_spec["screens"]) else f"Screen {i+1}"
            response_parts.append(f"\n{i+1}. **{screen_name}**: {url}")

    return {
        "messages": [AIMessage(content="\n".join(response_parts))],
        "design_spec": design_spec,
        "current_stage": "design_review",
        "pending_approval": True,
    }


async def design_iterate_node(state: CommanderState) -> dict[str, Any]:
    """
    Revise the design based on user feedback.
    Re-generates only the changed screens.
    """
    last_message = state["messages"][-1].content if state["messages"] else ""
    current_design = state.get("design_spec", {})
    product_name = state.get("product_name", "Product")

    result = await _llm_call(
        DESIGNER_SYSTEM_PROMPT,
        DESIGN_REVISION_PROMPT.format(
            current_design=json.dumps(current_design, indent=2, default=str),
            feedback=last_message,
        ),
        model=state.get("preferred_model"),
    )

    if isinstance(result, str):
        return {
            "messages": [AIMessage(content=f"🎨 **Revised Design**\n\n{result}")],
            "current_stage": "design_review",
            "pending_approval": True,
        }

    user_message = result.pop("user_message", "Here's the revised design.")

    # Update design spec
    revision_count = current_design.get("revision_count", 0) + 1
    feedback_history = current_design.get("feedback_history", []) + [last_message]

    design_spec = {
        "style": result.get("style", current_design.get("style", "modern")),
        "color_scheme": result.get("color_scheme", current_design.get("color_scheme", {})),
        "screens": result.get("screens", current_design.get("screens", [])),
        "mockup_urls": [],
        "approved": False,
        "revision_count": revision_count,
        "feedback_history": feedback_history,
    }

    # Re-generate mockups
    mockup_urls = await _generate_mockups(design_spec, product_name)
    design_spec["mockup_urls"] = mockup_urls

    response_parts = [f"🎨 **Revised Design (v{revision_count + 1})**\n\n{user_message}"]
    if mockup_urls:
        response_parts.append("\n\n📐 **Updated Mockups:**")
        for i, url in enumerate(mockup_urls):
            screen_name = design_spec["screens"][i]["name"] if i < len(design_spec["screens"]) else f"Screen {i+1}"
            response_parts.append(f"\n{i+1}. **{screen_name}**: {url}")

    return {
        "messages": [AIMessage(content="\n".join(response_parts))],
        "design_spec": design_spec,
        "current_stage": "design_review",
        "pending_approval": True,
    }


async def _generate_mockups(design_spec: dict, product_name: str) -> list[str]:
    """
    Generate actual mockup images for each screen in the design spec.

    Uses the mockup generation service. Returns a list of image URLs/paths.
    Falls back to text descriptions if image generation is unavailable.
    """
    from app.agents.services.mockup import generate_screen_mockup

    mockup_urls = []
    screens = design_spec.get("screens", [])

    for screen in screens[:4]:  # Max 4 screens
        prompt = screen.get("mockup_prompt", "")
        if not prompt:
            prompt = (
                f"A professional SaaS application screenshot for {product_name}. "
                f"Screen: {screen.get('name', 'unknown')}. "
                f"Style: {design_spec.get('style', 'modern')}. "
                f"Layout: {screen.get('layout_description', 'clean dashboard layout')}. "
                f"Colors: primary {design_spec.get('color_scheme', {}).get('primary', '#6366F1')}"
            )

        try:
            url = await generate_screen_mockup(
                prompt=prompt,
                screen_name=screen.get("name", "Screen"),
                product_name=product_name,
            )
            mockup_urls.append(url)
        except Exception as e:
            logger.warning("mockup.generation.failed", screen=screen.get("name"), error=str(e))
            mockup_urls.append(f"[Mockup pending: {screen.get('name', 'Screen')}]")

    return mockup_urls


# ─── PLANNING NODE ───────────────────────────────────────────────


async def plan_node(state: CommanderState) -> dict[str, Any]:
    """
    Present technology stack options with pros/cons for user selection.
    Also suggests pricing tiers for the SaaS product.
    """
    product_name = state.get("product_name", "Product")
    context = _extract_context(state)
    design = state.get("design_spec", {})
    validation = state.get("validation_report", {})

    features = validation.get("gaps_found", [])
    features_str = ", ".join(features) if features else "From product description"

    result = await _llm_call(
        COMMANDER_SYSTEM_PROMPT,
        PLANNING_PROMPT.format(
            product_name=product_name,
            description=context,
            features=features_str,
            design_style=design.get("style", "modern"),
        ),
        model=state.get("preferred_model"),
    )

    if isinstance(result, str):
        return {
            "messages": [AIMessage(content=f"🔧 **Stack Planning**\n\n{result}")],
            "current_stage": "plan_review",
            "pending_approval": True,
        }

    user_message = result.pop("user_message", "Here are the stack options.")

    # Build product plan from recommendations
    product_plan = {
        "name": product_name,
        "description": context,
        "features": features,
        "stack": result.get("recommended_stack", {}),
        "estimated_complexity": result.get("estimated_complexity", "medium"),
        "pricing_model": result.get("pricing_tiers"),
    }

    return {
        "messages": [AIMessage(content=f"🔧 **Stack Planning — {product_name}**\n\n{user_message}")],
        "product_plan": product_plan,
        "current_stage": "plan_review",
        "pending_approval": True,
    }


# ─── GENERAL CHAT NODE ───────────────────────────────────────────


async def chat_node(state: CommanderState) -> dict[str, Any]:
    """
    Handle general conversation — questions about the product, status checks, etc.
    Does NOT change state — just responds.
    """
    llm = get_llm_provider()
    context = _extract_context(state)
    last_message = state["messages"][-1].content if state["messages"] else ""
    stage = state.get("current_stage", "intake")

    response = await llm.complete(
        messages=[
            {"role": "system", "content": COMMANDER_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Context (current stage: {stage}):\n{context}\n\n"
                    f"User asks: {last_message}\n\n"
                    f"Respond helpfully. Don't change the pipeline stage. "
                    f"If the user seems to want to approve or proceed, "
                    f"remind them of the current stage and what action buttons are available."
                ),
            },
        ],
        json_mode=False,
        model=state.get("preferred_model"),
    )

    return {"messages": [AIMessage(content=response)]}


# ─── CONDITIONAL EDGES (Deterministic, no LLM) ──────────────────


def route_after_router(state: CommanderState) -> str:
    """Route to the correct node based on current_stage."""
    stage = state.get("current_stage", "intake")

    routing = {
        "intake": "intake",
        "validating": "validate",
        "validation_review": END,       # HITL pause
        "designing": "design",
        "design_review": END,           # HITL pause
        "design_iterating": "design_iterate",
        "planning": "plan",
        "plan_review": END,             # HITL pause
        "building": END,                # Celery workers handle this
        "qa": END,
        "approval": END,
        "provisioning": END,
        "deploying": END,
        "live": END,
        "paused": END,
        "error": END,
    }

    target = routing.get(stage)

    # For stages that should END, check if this is just a chat message
    if target is END and state.get("user_intent") == "chat":
        return "chat"

    return target or END


def route_after_intake(state: CommanderState) -> str:
    """After intake, either go to validation or wait for more input."""
    stage = state.get("current_stage", "intake")
    if stage == "validating":
        return "validate"
    return END  # Wait for user to confirm/provide more info


# ─── Graph Builder ────────────────────────────────────────────────


def build_commander_graph() -> StateGraph:
    """
    Build the Commander Agent orchestration graph.

    Flow:
    ┌─────────┐
    │  router  │ ← ENTRY POINT (deterministic)
    └────┬─────┘
         │
    ┌────▼─────┐     ┌──────────┐     ┌────────┐     ┌──────┐
    │  intake   │────▶│ validate  │────▶│ design  │────▶│ plan │
    └──────────┘     └────┬─────┘     └────┬────┘     └──┬───┘
                          │ HITL           │ HITL         │ HITL
                          │               │              │
                     ┌────▼─────┐   ┌─────▼──────┐      │
                     │  (wait)  │   │design_iter  │      │
                     └──────────┘   └────────────┘      END
    """
    graph = StateGraph(CommanderState)

    # Nodes
    graph.add_node("router", router_node)
    graph.add_node("intake", intake_node)
    graph.add_node("validate", validate_node)
    graph.add_node("design", design_node)
    graph.add_node("design_iterate", design_iterate_node)
    graph.add_node("plan", plan_node)
    graph.add_node("chat", chat_node)

    # Entry point → deterministic router
    graph.set_entry_point("router")

    # Router → routes to correct node
    graph.add_conditional_edges("router", route_after_router)

    # Intake → either validate or wait for more info
    graph.add_conditional_edges("intake", route_after_intake)

    # All specialist nodes pause after their work (HITL)
    graph.add_edge("validate", END)
    graph.add_edge("design", END)
    graph.add_edge("design_iterate", END)
    graph.add_edge("plan", END)
    graph.add_edge("chat", END)

    return graph


def create_commander(checkpointer: Any = None) -> Any:
    """
    Create a compiled Commander Agent graph with state persistence.

    Args:
        checkpointer: LangGraph checkpointer for state persistence.
                      Defaults to in-memory for development.
    """
    if checkpointer is None:
        checkpointer = MemorySaver()

    graph = build_commander_graph()
    return graph.compile(checkpointer=checkpointer)
