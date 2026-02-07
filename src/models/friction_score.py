"""Friction score models — SQLAlchemy ORM and Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Float, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


# ---------------------------------------------------------------------------
# SQLAlchemy ORM model
# ---------------------------------------------------------------------------

class FrictionScoreRecord(Base):
    """Persisted friction score for a topic × jurisdiction pair."""

    __tablename__ = "friction_scores"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    regulatory_topic: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    jurisdiction: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    state_code: Mapped[Optional[str]] = mapped_column(String(2), nullable=True, index=True)

    # Core score components
    friction_score: Mapped[float] = mapped_column(Float, nullable=False)
    query_frequency: Mapped[int] = mapped_column(Integer, nullable=False)
    mean_follow_ups: Mapped[float] = mapped_column(Float, nullable=False)
    mean_satisfaction: Mapped[float] = mapped_column(Float, nullable=False)

    # Ranking
    jurisdiction_rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    national_rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Cost estimation
    estimated_time_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    estimated_cost_per_project: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    estimated_annual_industry_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    affected_projects_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Metadata
    timeframe_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timeframe_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_friction_topic_jurisdiction", "regulatory_topic", "jurisdiction"),
        Index("ix_friction_score_desc", friction_score.desc()),
    )


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class FrictionScoreOut(BaseModel):
    """API response for a friction score."""

    id: str
    regulatory_topic: str
    jurisdiction: str
    state_code: Optional[str] = None
    friction_score: float
    query_frequency: int
    mean_follow_ups: float
    mean_satisfaction: float
    jurisdiction_rank: Optional[int] = None
    national_rank: Optional[int] = None
    estimated_time_hours: Optional[float] = None
    estimated_cost_per_project: Optional[float] = None
    estimated_annual_industry_cost: Optional[float] = None
    affected_projects_count: Optional[int] = None
    timeframe_start: datetime
    timeframe_end: datetime
    calculated_at: datetime

    model_config = {"from_attributes": True}


class FrictionScoreSummary(BaseModel):
    """Compact summary for listings and dashboards."""

    regulatory_topic: str
    jurisdiction: str
    friction_score: float
    jurisdiction_rank: Optional[int] = None
    estimated_annual_industry_cost: Optional[float] = None
    query_frequency: int

    model_config = {"from_attributes": True}


class FrictionScoreRequest(BaseModel):
    """Parameters for an on-demand friction score calculation."""

    regulatory_topic: str
    jurisdiction: str
    timeframe_months: int = Field(default=6, ge=1, le=24)
