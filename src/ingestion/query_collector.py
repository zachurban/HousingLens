"""Query metadata collector — ingests queries from HousingMind.

Supports both real-time webhook ingestion and batch import.
All query text is redacted and hashed before storage.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.query_metadata import (
    QueryMetadataBatch,
    QueryMetadataIn,
    QueryMetadataOut,
    QueryMetadataRecord,
)
from src.utils.privacy import hash_text, redact_pii

logger = logging.getLogger(__name__)


async def ingest_query(
    session: AsyncSession,
    payload: QueryMetadataIn,
) -> QueryMetadataOut:
    """Ingest a single query metadata record.

    1. Redact any PII from the optional query_text field.
    2. Compute a content hash for deduplication.
    3. Persist to PostgreSQL.
    """
    # Privacy: redact and hash
    redaction = redact_pii(payload.query_text)
    if redaction.redaction_count > 0:
        logger.info(
            "Redacted %d PII entities (%s) from incoming query",
            redaction.redaction_count,
            ", ".join(redaction.entities_found),
        )

    record = QueryMetadataRecord(
        query_hash=redaction.content_hash,
        query_category=payload.query_category,
        jurisdiction=payload.jurisdiction,
        state_code=payload.state_code,
        user_type=payload.user_type.value if payload.user_type else None,
        project_stage=payload.project_stage.value if payload.project_stage else None,
        unit_count=payload.unit_count,
        timestamp=payload.timestamp or datetime.now(timezone.utc),
        result_confidence=payload.result_confidence,
        user_satisfaction=payload.user_satisfaction.value if payload.user_satisfaction else None,
        follow_up_queries=payload.follow_up_queries,
        source_system="housingmind",
        processing_status="processed",
    )

    session.add(record)
    await session.flush()

    logger.info("Ingested query %s [%s / %s]", record.id, record.query_category, record.jurisdiction)
    return QueryMetadataOut.model_validate(record)


async def ingest_batch(
    session: AsyncSession,
    batch: QueryMetadataBatch,
) -> list[QueryMetadataOut]:
    """Ingest a batch of query metadata records."""
    results: list[QueryMetadataOut] = []
    for payload in batch.queries:
        out = await ingest_query(session, payload)
        results.append(out)
    logger.info("Batch ingested %d queries", len(results))
    return results


async def get_queries_by_topic_and_jurisdiction(
    session: AsyncSession,
    topic: str,
    jurisdiction: str,
    since: datetime | None = None,
) -> list[QueryMetadataRecord]:
    """Retrieve query records filtered by topic and jurisdiction."""
    stmt = (
        select(QueryMetadataRecord)
        .where(QueryMetadataRecord.query_category == topic)
        .where(QueryMetadataRecord.jurisdiction == jurisdiction)
    )
    if since is not None:
        stmt = stmt.where(QueryMetadataRecord.timestamp >= since)
    stmt = stmt.order_by(QueryMetadataRecord.timestamp.desc())

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_queries_by_jurisdiction(
    session: AsyncSession,
    jurisdiction: str,
    since: datetime | None = None,
    limit: int = 1000,
) -> list[QueryMetadataRecord]:
    """Retrieve query records for a jurisdiction."""
    stmt = (
        select(QueryMetadataRecord)
        .where(QueryMetadataRecord.jurisdiction == jurisdiction)
    )
    if since is not None:
        stmt = stmt.where(QueryMetadataRecord.timestamp >= since)
    stmt = stmt.order_by(QueryMetadataRecord.timestamp.desc()).limit(limit)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def count_queries_by_category(
    session: AsyncSession,
    jurisdiction: str | None = None,
) -> dict[str, int]:
    """Return {category: count} for all stored queries."""
    from sqlalchemy import func as sqlfunc

    stmt = (
        select(
            QueryMetadataRecord.query_category,
            sqlfunc.count(QueryMetadataRecord.id).label("cnt"),
        )
        .group_by(QueryMetadataRecord.query_category)
    )
    if jurisdiction:
        stmt = stmt.where(QueryMetadataRecord.jurisdiction == jurisdiction)

    result = await session.execute(stmt)
    return {row.query_category: row.cnt for row in result}
