"""Webhook receivers for real-time data ingestion.

HousingMind pushes query metadata here after each user interaction.
"""

from __future__ import annotations

import hashlib
import hmac
import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from src.ingestion.query_collector import ingest_batch, ingest_query
from src.models.database import get_db
from src.models.query_metadata import QueryMetadataBatch, QueryMetadataIn, QueryMetadataOut

logger = logging.getLogger(__name__)
router = APIRouter()


def _verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify HMAC-SHA256 webhook signature."""
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@router.post("/housingmind/query", response_model=QueryMetadataOut)
async def receive_query(
    payload: QueryMetadataIn,
    request: Request,
    x_webhook_signature: str | None = Header(None),
    session: AsyncSession = Depends(get_db),
) -> QueryMetadataOut:
    """Receive a single query metadata record from HousingMind.

    Optionally validates an HMAC-SHA256 signature if the
    X-Webhook-Signature header is present.
    """
    settings = get_settings()

    if x_webhook_signature:
        body = await request.body()
        if not _verify_signature(body, x_webhook_signature, settings.housingmind_webhook_secret):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    result = await ingest_query(session, payload)
    logger.info("Webhook: ingested query %s", result.id)
    return result


@router.post("/housingmind/batch", response_model=list[QueryMetadataOut])
async def receive_batch(
    batch: QueryMetadataBatch,
    request: Request,
    x_webhook_signature: str | None = Header(None),
    session: AsyncSession = Depends(get_db),
) -> list[QueryMetadataOut]:
    """Receive a batch of query metadata records from HousingMind."""
    settings = get_settings()

    if x_webhook_signature:
        body = await request.body()
        if not _verify_signature(body, x_webhook_signature, settings.housingmind_webhook_secret):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    results = await ingest_batch(session, batch)
    logger.info("Webhook: batch ingested %d queries", len(results))
    return results
