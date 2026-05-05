"""
Commander Agent — State Definition.

The shared state that flows through the entire LangGraph orchestration graph.
Every node reads from and writes to this state.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class ProductPlan(TypedDict, total=False):
    """Structured plan produced by the planning phase."""
    name: str
    description: str
    target_audience: str
    features: list[str]
    stack: dict[str, str]           # e.g. {"frontend": "Next.js", "backend": "FastAPI", ...}
    deployment_target: str           # e.g. "vercel", "netlify", "railway"
    custom_domain: str | None
    estimated_complexity: Literal["simple", "medium", "complex"]
    pricing_model: dict | None       # Agent-generated pricing for the SaaS


class ValidationReport(TypedDict, total=False):
    """Market validation results from the Validator Agent."""
    market_size: str
    competitors: list[dict[str, str]]
    gaps_found: list[str]
    feasibility_score: float         # 0.0 to 1.0
    revenue_potential: str
    recommendation: Literal["build", "pivot", "skip"]
    reasoning: str


class DesignSpec(TypedDict, total=False):
    """Design specification from the Designer Agent."""
    style: str                       # e.g. "modern", "minimal", "bold"
    color_scheme: dict[str, str]
    screens: list[dict[str, Any]]    # Screen mockup references
    mockup_urls: list[str]           # URLs/paths to generated mockup images
    approved: bool
    revision_count: int
    feedback_history: list[str]


# All possible stages in the pipeline
StageType = Literal[
    "intake",
    "validating",
    "validation_review",
    "designing",
    "design_review",
    "design_iterating",
    "planning",
    "plan_review",
    "building",
    "qa",
    "approval",
    "provisioning",
    "deploying",
    "live",
    "paused",
    "error",
]


class CommanderState(TypedDict):
    """
    The master state for the Commander Agent graph.

    This state is shared across all nodes and persisted
    via LangGraph's checkpointer for resumable workflows.
    """

    # ─── Conversation ─────────────────────────────────────────────
    messages: Annotated[list[BaseMessage], add_messages]

    # ─── Product Identity ─────────────────────────────────────────
    product_id: str
    product_name: str

    # ─── Pipeline Stage Tracking ──────────────────────────────────
    current_stage: StageType

    # ─── User Intent (set by the router to drive deterministic edges) ──
    user_intent: Literal[
        "new_idea",           # User sent a new product idea
        "approve",            # User approved the current stage
        "reject",             # User rejected / wants to skip
        "revise",             # User wants changes to current output
        "provide_feedback",   # User provided feedback / additional info
        "proceed",            # User wants to move to next stage
        "chat",               # General conversation / questions
    ] | None

    # ─── Validation ───────────────────────────────────────────────
    validation_report: ValidationReport | None

    # ─── Design ───────────────────────────────────────────────────
    design_spec: DesignSpec | None

    # ─── Planning ─────────────────────────────────────────────────
    product_plan: ProductPlan | None

    # ─── Agent Outputs (accumulated from specialists) ─────────────
    agent_outputs: Annotated[list[dict[str, Any]], operator.add]

    # ─── Generated Files ──────────────────────────────────────────
    generated_files: list[dict[str, str]]  # [{"path": ..., "content": ..., "agent": ...}]

    # ─── Approval ─────────────────────────────────────────────────
    pending_approval: bool
    approved: bool | None

    # ─── Deployment ───────────────────────────────────────────────
    deployment_url: str | None

    # ─── Memory Context ───────────────────────────────────────────
    memory_context: list[str]

    # ─── Error Handling ───────────────────────────────────────────
    error: str | None

    # ─── Model Selection ──────────────────────────────────────────
    preferred_model: str | None
