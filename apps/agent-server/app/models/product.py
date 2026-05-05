"""
Creator Agent Server — Database Models.

SQLAlchemy models for products, conversations, and agent state.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# ─── Enums ────────────────────────────────────────────────────────


class ProductStatus(str, enum.Enum):
    """Lifecycle status of a product."""
    IDEA = "idea"
    VALIDATING = "validating"
    VALIDATED = "validated"
    REJECTED = "rejected"
    DESIGNING = "designing"
    DESIGN_APPROVED = "design_approved"
    PLANNING = "planning"
    BUILDING = "building"
    REVIEWING = "reviewing"
    DEPLOYING = "deploying"
    LIVE = "live"
    PAUSED = "paused"
    ARCHIVED = "archived"


class MessageRole(str, enum.Enum):
    """Who sent the message."""
    USER = "user"
    COMMANDER = "commander"
    VALIDATOR = "validator"
    DESIGNER = "designer"
    UI_AGENT = "ui_agent"
    BACKEND_AGENT = "backend_agent"
    AI_FEATURE_AGENT = "ai_feature_agent"
    DATA_AGENT = "data_agent"
    QA_AGENT = "qa_agent"
    DEVOPS_AGENT = "devops_agent"
    SYSTEM = "system"


class AgentTaskStatus(str, enum.Enum):
    """Status of an individual agent task."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# ─── Models ───────────────────────────────────────────────────────


class Product(Base):
    """
    A SaaS product being built by the Creator system.
    Each product goes through the full pipeline: idea → validate → design → build → deploy.
    """
    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ProductStatus] = mapped_column(
        Enum(ProductStatus), default=ProductStatus.IDEA, nullable=False
    )
    priority: Mapped[int] = mapped_column(default=0)

    # Stack choices (populated during planning phase)
    stack_config: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Validation results
    validation_report: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Design mockup references
    design_assets: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Deployment info
    deployment_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    github_repo: Mapped[str | None] = mapped_column(String(512), nullable=True)
    custom_domain: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # LLM preferences for this product
    preferred_model: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    messages: Mapped[list[Message]] = relationship(
        back_populates="product", cascade="all, delete-orphan", lazy="selectin"
    )
    agent_tasks: Mapped[list[AgentTask]] = relationship(
        back_populates="product", cascade="all, delete-orphan", lazy="selectin"
    )
    generated_files: Mapped[list[GeneratedFile]] = relationship(
        back_populates="product", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        Index("ix_products_status", "status"),
        Index("ix_products_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Product {self.name!r} [{self.status.value}]>"


class Message(Base):
    """
    A message in the conversation for a product.
    Tracks the full dialogue between user and agents.
    """
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[MessageRole] = mapped_column(Enum(MessageRole), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Optional structured data (inline keyboards shown, choices made, etc.)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    product: Mapped[Product] = relationship(back_populates="messages")

    __table_args__ = (
        Index("ix_messages_product_id", "product_id"),
        Index("ix_messages_created_at", "created_at"),
    )


class AgentTask(Base):
    """
    A discrete task assigned to a specialist agent.
    Tracks what each agent is doing and its result.
    """
    __tablename__ = "agent_tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AgentTaskStatus] = mapped_column(
        Enum(AgentTaskStatus), default=AgentTaskStatus.PENDING, nullable=False
    )

    # Input provided to the agent
    input_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Output from the agent
    output_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Error information if task failed
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    product: Mapped[Product] = relationship(back_populates="agent_tasks")

    __table_args__ = (
        Index("ix_agent_tasks_product_id", "product_id"),
        Index("ix_agent_tasks_status", "status"),
    )


class GeneratedFile(Base):
    """
    A file generated by the agent system for a product.
    Tracks all code, config, and asset files.
    """
    __tablename__ = "generated_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Which agent generated this file
    generated_by: Mapped[str] = mapped_column(String(100), nullable=False)

    # Approval status
    approved: Mapped[bool | None] = mapped_column(default=None, nullable=True)

    # Version tracking
    version: Mapped[int] = mapped_column(default=1)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    product: Mapped[Product] = relationship(back_populates="generated_files")

    __table_args__ = (
        Index("ix_generated_files_product_id", "product_id"),
        Index("ix_generated_files_path", "file_path"),
    )
