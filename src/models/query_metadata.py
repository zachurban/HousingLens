"""Query metadata models — SQLAlchemy ORM and Pydantic schemas."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Enum, Float, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class UserType(str, enum.Enum):
    AFFORDABLE_HOUSING_DEVELOPER = "Affordable Housing Developer"
    MARKET_RATE_DEVELOPER = "Market Rate Developer"
    PUBLIC_HOUSING_AUTHORITY = "Public Housing Authority"
    POLICY_ANALYST = "Policy Analyst"
    ARCHITECT = "Architect"
    ATTORNEY = "Attorney"
    CONSULTANT = "Consultant"
    GOVERNMENT_OFFICIAL = "Government Official"
    OTHER = "Other"


class ProjectStage(str, enum.Enum):
    PRE_ENTITLEMENT = "Pre-Entitlement"
    ENTITLEMENT = "Entitlement"
    DESIGN = "Design"
    PERMITTING = "Permitting"
    CONSTRUCTION = "Construction"
    OCCUPANCY = "Occupancy"
    OPERATIONS = "Operations"
    RESEARCH = "Research"


class SatisfactionRating(str, enum.Enum):
    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"
    NEUTRAL = "neutral"


# ---------------------------------------------------------------------------
# SQLAlchemy ORM model
# ---------------------------------------------------------------------------

class QueryMetadataRecord(Base):
    """Persistent storage for anonymized query metadata."""

    __tablename__ = "query_metadata"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    query_hash: Mapped[str] = mapped_column(String(64), nullable=False, comment="SHA-256 of redacted query text")
    query_category: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    jurisdiction: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    state_code: Mapped[Optional[str]] = mapped_column(String(2), nullable=True, index=True)
    user_type: Mapped[Optional[str]] = mapped_column(Enum(UserType, name="user_type_enum"), nullable=True)
    project_stage: Mapped[Optional[str]] = mapped_column(Enum(ProjectStage, name="project_stage_enum"), nullable=True)
    unit_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    result_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    user_satisfaction: Mapped[Optional[str]] = mapped_column(
        Enum(SatisfactionRating, name="satisfaction_enum"), nullable=True
    )
    follow_up_queries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source_system: Mapped[str] = mapped_column(String(64), nullable=False, default="housingmind")
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False, default="processed")
    raw_metadata: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="JSON blob of extra metadata")

    __table_args__ = (
        Index("ix_query_metadata_ts_category", "timestamp", "query_category"),
        Index("ix_query_metadata_ts_jurisdiction", "timestamp", "jurisdiction"),
        Index("ix_query_metadata_jurisdiction_category", "jurisdiction", "query_category"),
    )


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class QueryMetadataIn(BaseModel):
    """Inbound payload from HousingMind webhook."""

    query_text: Optional[str] = Field(None, description="Will be redacted and hashed on ingestion")
    query_category: str
    jurisdiction: str
    state_code: Optional[str] = None
    user_type: Optional[UserType] = None
    project_stage: Optional[ProjectStage] = None
    unit_count: Optional[int] = None
    timestamp: Optional[datetime] = None
    result_confidence: Optional[float] = None
    user_satisfaction: Optional[SatisfactionRating] = None
    follow_up_queries: int = 0

    model_config = {"from_attributes": True}


class QueryMetadataOut(BaseModel):
    """Public-facing query metadata (no PII)."""

    id: str
    query_hash: str
    query_category: str
    jurisdiction: str
    state_code: Optional[str] = None
    user_type: Optional[UserType] = None
    project_stage: Optional[ProjectStage] = None
    unit_count: Optional[int] = None
    timestamp: datetime
    result_confidence: Optional[float] = None
    user_satisfaction: Optional[SatisfactionRating] = None
    follow_up_queries: int

    model_config = {"from_attributes": True}


class QueryMetadataBatch(BaseModel):
    """Batch ingest payload."""

    queries: list[QueryMetadataIn]
