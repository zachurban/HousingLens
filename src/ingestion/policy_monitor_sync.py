"""Sync data from Housing Policy Monitor.

Polls the Housing Policy Monitor API for:
- Meeting transcript summaries
- Federal Register updates
- Policy change notifications

Results are stored locally for cross-referencing in trend detection.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import get_settings

logger = logging.getLogger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30))
async def fetch_meeting_transcripts(
    since: datetime | None = None,
    jurisdiction: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch meeting transcript summaries from Housing Policy Monitor.

    Returns a list of transcript metadata dicts with keys:
        meeting_id, jurisdiction, date, topics, summary_text
    """
    settings = get_settings()
    params: dict[str, str] = {}
    if since:
        params["since"] = since.isoformat()
    if jurisdiction:
        params["jurisdiction"] = jurisdiction

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{settings.housing_policy_monitor_api_url}/api/v1/transcripts",
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()

    transcripts = data.get("transcripts", [])
    logger.info("Fetched %d transcripts from Housing Policy Monitor", len(transcripts))
    return transcripts


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30))
async def fetch_federal_register_updates(
    topic: str | None = None,
    since: datetime | None = None,
) -> list[dict[str, Any]]:
    """Fetch Federal Register document metadata from Housing Policy Monitor.

    Returns a list of dicts with keys:
        document_id, title, agency, publication_date, document_type, topics, url
    """
    settings = get_settings()
    params: dict[str, str] = {}
    if topic:
        params["topic"] = topic
    if since:
        params["since"] = since.isoformat()

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{settings.housing_policy_monitor_api_url}/api/v1/federal-register",
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()

    documents = data.get("documents", [])
    logger.info("Fetched %d Federal Register documents", len(documents))
    return documents


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30))
async def fetch_policy_changes(
    jurisdiction: str | None = None,
    since: datetime | None = None,
) -> list[dict[str, Any]]:
    """Fetch policy change notifications from Housing Policy Monitor.

    Returns a list of dicts with keys:
        change_id, jurisdiction, policy_area, change_type,
        effective_date, summary, impact_assessment
    """
    settings = get_settings()
    params: dict[str, str] = {}
    if jurisdiction:
        params["jurisdiction"] = jurisdiction
    if since:
        params["since"] = since.isoformat()

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{settings.housing_policy_monitor_api_url}/api/v1/policy-changes",
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()

    changes = data.get("changes", [])
    logger.info("Fetched %d policy changes", len(changes))
    return changes


async def count_topic_mentions_in_meetings(
    topic: str,
    since: datetime | None = None,
) -> int:
    """Count how many meeting transcripts mention a given topic.

    Used by trend detection to cross-reference query spikes with
    municipal meeting activity.
    """
    transcripts = await fetch_meeting_transcripts(since=since)
    topic_lower = topic.lower()
    count = 0
    for t in transcripts:
        topics_list: list[str] = t.get("topics", [])
        summary: str = t.get("summary_text", "")
        if topic_lower in summary.lower() or any(topic_lower in tp.lower() for tp in topics_list):
            count += 1
    return count


async def search_federal_register_for_topic(topic: str) -> list[dict[str, Any]]:
    """Convenience wrapper: search Federal Register for a specific topic."""
    return await fetch_federal_register_updates(topic=topic)
