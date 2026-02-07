"""Transcript parser — extracts topics and mentions from meeting transcripts.

Provides lightweight NLP to identify regulatory topics discussed in
municipal meeting transcripts without requiring external ML services.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


# Common regulatory topics in housing/zoning contexts
REGULATORY_TOPICS: list[str] = [
    "Parking Requirements",
    "Setback Requirements",
    "Height Restrictions",
    "Density Limits",
    "Affordable Housing Mandates",
    "Inclusionary Zoning",
    "Environmental Review",
    "Historic Preservation",
    "Impact Fees",
    "Design Review",
    "Community Benefits",
    "Transit-Oriented Development",
    "Accessory Dwelling Units",
    "Mixed-Use Zoning",
    "Lot Coverage",
    "Open Space Requirements",
    "Stormwater Management",
    "ADA Compliance",
    "Fair Housing",
    "LIHTC",
    "Section 8",
    "Public Housing",
    "Rent Control",
    "Tenant Protections",
    "Building Code",
    "Fire Code",
    "Energy Code",
    "Green Building",
    "Noise Ordinance",
    "Sign Regulations",
]

# Compile patterns once
_TOPIC_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (topic, re.compile(re.escape(topic), re.IGNORECASE))
    for topic in REGULATORY_TOPICS
]


@dataclass
class TranscriptAnalysis:
    """Result of parsing a meeting transcript."""

    meeting_id: str
    jurisdiction: str
    date: str
    topics_found: list[str] = field(default_factory=list)
    topic_mention_counts: dict[str, int] = field(default_factory=dict)
    key_phrases: list[str] = field(default_factory=list)


def parse_transcript(transcript: dict[str, Any]) -> TranscriptAnalysis:
    """Analyze a single meeting transcript for regulatory topics.

    Args:
        transcript: Dict with keys meeting_id, jurisdiction, date,
                    summary_text, and optionally topics.

    Returns:
        TranscriptAnalysis with detected topics and mention counts.
    """
    text: str = transcript.get("summary_text", "")
    explicit_topics: list[str] = transcript.get("topics", [])

    analysis = TranscriptAnalysis(
        meeting_id=transcript.get("meeting_id", "unknown"),
        jurisdiction=transcript.get("jurisdiction", "unknown"),
        date=transcript.get("date", "unknown"),
    )

    # Check for known regulatory topics
    for topic, pattern in _TOPIC_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            analysis.topics_found.append(topic)
            analysis.topic_mention_counts[topic] = len(matches)

    # Include explicitly tagged topics
    for t in explicit_topics:
        if t not in analysis.topics_found:
            analysis.topics_found.append(t)
            analysis.topic_mention_counts.setdefault(t, 1)

    # Extract key phrases (sentences containing regulatory keywords)
    _regulation_keywords = re.compile(
        r"\b(?:require|mandate|restrict|prohibit|limit|amend|revise|adopt|repeal|waive)\w*\b",
        re.IGNORECASE,
    )
    sentences = re.split(r"[.!?]+", text)
    for sentence in sentences:
        sentence = sentence.strip()
        if sentence and _regulation_keywords.search(sentence):
            analysis.key_phrases.append(sentence)

    return analysis


def batch_parse_transcripts(
    transcripts: list[dict[str, Any]],
) -> list[TranscriptAnalysis]:
    """Parse multiple transcripts and return analyses."""
    return [parse_transcript(t) for t in transcripts]


def aggregate_topic_mentions(
    analyses: list[TranscriptAnalysis],
) -> dict[str, int]:
    """Aggregate topic mention counts across multiple transcript analyses.

    Returns:
        {topic: total_mentions} sorted by mentions descending.
    """
    totals: dict[str, int] = {}
    for analysis in analyses:
        for topic, count in analysis.topic_mention_counts.items():
            totals[topic] = totals.get(topic, 0) + count

    return dict(sorted(totals.items(), key=lambda x: x[1], reverse=True))
