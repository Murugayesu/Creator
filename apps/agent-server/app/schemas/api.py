"""
Creator Agent Server — API Schemas.

Pydantic models for request/response validation.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.product import AgentTaskStatus, ProductStatus


# ─── Product Schemas ──────────────────────────────────────────────


class ProductCreate(BaseModel):
    """Create a new product from an idea."""
    name: str = Field(..., min_length=1, max_length=255, description="Product name")
    description: str = Field(..., min_length=1, description="Product idea description")
    preferred_model: str | None = Field(None, description="Preferred LLM model")


class ProductUpdate(BaseModel):
    """Update product details."""
    name: str | None = None
    description: str | None = None
    status: ProductStatus | None = None
    priority: int | None = None
    stack_config: dict | None = None
    preferred_model: str | None = None


class ProductResponse(BaseModel):
    """Product response with full details."""
    id: uuid.UUID
    name: str
    description: str
    status: ProductStatus
    priority: int
    stack_config: dict | None
    validation_report: dict | None
    design_assets: dict | None
    deployment_url: str | None
    github_repo: str | None
    custom_domain: str | None
    preferred_model: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    """Paginated list of products."""
    products: list[ProductResponse]
    total: int


# ─── Chat Schemas ─────────────────────────────────────────────────


class ChatMessage(BaseModel):
    """A chat message from the user."""
    content: str = Field(..., min_length=1, description="Message content")
    product_id: uuid.UUID = Field(..., description="Product to chat about")
    intent: str | None = Field(
        None,
        description=(
            "Explicit user intent: approve, reject, revise, provide_feedback, proceed, chat. "
            "If set, bypasses intent classification."
        ),
    )


class ChatResponse(BaseModel):
    """Response from an agent."""
    role: str
    content: str
    metadata: dict | None = None


# ─── Agent Task Schemas ───────────────────────────────────────────


class AgentTaskResponse(BaseModel):
    """Status of an agent task."""
    id: uuid.UUID
    agent_name: str
    task_description: str
    status: AgentTaskStatus
    output_data: dict | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Approval Schemas ─────────────────────────────────────────────


class ApprovalDecision(BaseModel):
    """User's approval decision on generated code."""
    product_id: uuid.UUID
    approved_file_ids: list[uuid.UUID] = Field(default_factory=list)
    rejected_file_ids: list[uuid.UUID] = Field(default_factory=list)
    feedback: str | None = None


class ApprovalResponse(BaseModel):
    """Result of the approval decision."""
    product_id: uuid.UUID
    approved_count: int
    rejected_count: int
    next_step: str


# ─── LLM Configuration Schemas ────────────────────────────────────


class ModelInfo(BaseModel):
    """Information about an available LLM model."""
    name: str
    provider: str
    is_local: bool
    is_available: bool
    description: str


class ModelListResponse(BaseModel):
    """List of available LLM models."""
    models: list[ModelInfo]
    current_default: str


# ─── SSE Event Schemas ────────────────────────────────────────────


class SSEEvent(BaseModel):
    """Server-Sent Event payload."""
    event: str = Field(..., description="Event type: message, status, progress, error, done")
    data: dict


class AgentProgressEvent(BaseModel):
    """Progress update from an agent."""
    agent_name: str
    status: str
    message: str
    progress: float | None = None  # 0.0 to 1.0
