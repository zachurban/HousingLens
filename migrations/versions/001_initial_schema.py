"""Initial schema — query_metadata, friction_scores, trend_alerts.

Revision ID: 001_initial
Revises: None
Create Date: 2026-02-07
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers
revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- Enums ---
    user_type_enum = sa.Enum(
        "Affordable Housing Developer",
        "Market Rate Developer",
        "Public Housing Authority",
        "Policy Analyst",
        "Architect",
        "Attorney",
        "Consultant",
        "Government Official",
        "Other",
        name="user_type_enum",
    )
    project_stage_enum = sa.Enum(
        "Pre-Entitlement",
        "Entitlement",
        "Design",
        "Permitting",
        "Construction",
        "Occupancy",
        "Operations",
        "Research",
        name="project_stage_enum",
    )
    satisfaction_enum = sa.Enum(
        "thumbs_up",
        "thumbs_down",
        "neutral",
        name="satisfaction_enum",
    )

    # --- query_metadata ---
    op.create_table(
        "query_metadata",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("query_hash", sa.String(64), nullable=False),
        sa.Column("query_category", sa.String(256), nullable=False),
        sa.Column("jurisdiction", sa.String(256), nullable=False),
        sa.Column("state_code", sa.String(2), nullable=True),
        sa.Column("user_type", user_type_enum, nullable=True),
        sa.Column("project_stage", project_stage_enum, nullable=True),
        sa.Column("unit_count", sa.Integer, nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("result_confidence", sa.Float, nullable=True),
        sa.Column("user_satisfaction", satisfaction_enum, nullable=True),
        sa.Column("follow_up_queries", sa.Integer, nullable=False, server_default="0"),
        sa.Column("source_system", sa.String(64), nullable=False, server_default="housingmind"),
        sa.Column("processing_status", sa.String(32), nullable=False, server_default="processed"),
        sa.Column("raw_metadata", sa.Text, nullable=True),
    )
    op.create_index("ix_query_metadata_query_category", "query_metadata", ["query_category"])
    op.create_index("ix_query_metadata_jurisdiction", "query_metadata", ["jurisdiction"])
    op.create_index("ix_query_metadata_state_code", "query_metadata", ["state_code"])
    op.create_index("ix_query_metadata_ts_category", "query_metadata", ["timestamp", "query_category"])
    op.create_index("ix_query_metadata_ts_jurisdiction", "query_metadata", ["timestamp", "jurisdiction"])
    op.create_index("ix_query_metadata_jurisdiction_category", "query_metadata", ["jurisdiction", "query_category"])

    # --- friction_scores ---
    op.create_table(
        "friction_scores",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("regulatory_topic", sa.String(256), nullable=False),
        sa.Column("jurisdiction", sa.String(256), nullable=False),
        sa.Column("state_code", sa.String(2), nullable=True),
        sa.Column("friction_score", sa.Float, nullable=False),
        sa.Column("query_frequency", sa.Integer, nullable=False),
        sa.Column("mean_follow_ups", sa.Float, nullable=False),
        sa.Column("mean_satisfaction", sa.Float, nullable=False),
        sa.Column("jurisdiction_rank", sa.Integer, nullable=True),
        sa.Column("national_rank", sa.Integer, nullable=True),
        sa.Column("estimated_time_hours", sa.Float, nullable=True),
        sa.Column("estimated_cost_per_project", sa.Float, nullable=True),
        sa.Column("estimated_annual_industry_cost", sa.Float, nullable=True),
        sa.Column("affected_projects_count", sa.Integer, nullable=True),
        sa.Column("timeframe_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timeframe_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("notes", sa.Text, nullable=True),
    )
    op.create_index("ix_friction_regulatory_topic", "friction_scores", ["regulatory_topic"])
    op.create_index("ix_friction_jurisdiction", "friction_scores", ["jurisdiction"])
    op.create_index("ix_friction_state_code", "friction_scores", ["state_code"])
    op.create_index("ix_friction_topic_jurisdiction", "friction_scores", ["regulatory_topic", "jurisdiction"])
    op.create_index("ix_friction_score_desc", "friction_scores", [sa.text("friction_score DESC")])

    # --- trend_alerts ---
    op.create_table(
        "trend_alerts",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("alert_type", sa.String(64), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("topic", sa.String(256), nullable=False),
        sa.Column("jurisdiction", sa.String(256), nullable=True),
        sa.Column("query_increase_pct", sa.Float, nullable=True),
        sa.Column("baseline_mean", sa.Float, nullable=True),
        sa.Column("recent_mean", sa.Float, nullable=True),
        sa.Column("std_deviations_above", sa.Float, nullable=True),
        sa.Column("meeting_mentions_count", sa.Integer, nullable=True),
        sa.Column("federal_register_hits", sa.Integer, nullable=True),
        sa.Column("predicted_cost_impact", sa.Float, nullable=True),
        sa.Column("estimated_timeline", sa.String(256), nullable=True),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_trend_alert_type", "trend_alerts", ["alert_type"])
    op.create_index("ix_trend_severity", "trend_alerts", ["severity"])
    op.create_index("ix_trend_topic", "trend_alerts", ["topic"])
    op.create_index("ix_trend_jurisdiction", "trend_alerts", ["jurisdiction"])


def downgrade() -> None:
    op.drop_table("trend_alerts")
    op.drop_table("friction_scores")
    op.drop_table("query_metadata")

    op.execute("DROP TYPE IF EXISTS satisfaction_enum")
    op.execute("DROP TYPE IF EXISTS project_stage_enum")
    op.execute("DROP TYPE IF EXISTS user_type_enum")
