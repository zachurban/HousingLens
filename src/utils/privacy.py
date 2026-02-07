"""PII redaction and privacy utilities.

Provides text redaction for query content before storage, ensuring no
personally identifiable information persists in the analytics database.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from config.settings import get_settings


@dataclass
class RedactionResult:
    """Result of a PII redaction pass."""

    redacted_text: str
    content_hash: str
    entities_found: list[str] = field(default_factory=list)
    redaction_count: int = 0


# Compiled patterns for common PII
_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")),
    ("PHONE", re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("CREDIT_CARD", re.compile(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b")),
    ("IP_ADDRESS", re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
    # Street addresses (simplified — catches "123 Main St" style)
    ("ADDRESS", re.compile(
        r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s+){1,3}"
        r"(?:St(?:reet)?|Ave(?:nue)?|Blvd|Dr(?:ive)?|Rd|Ln|Ct|Pl|Way)\b",
        re.IGNORECASE,
    )),
    # Names preceded by common titles
    ("NAME", re.compile(r"\b(?:Mr|Mrs|Ms|Dr|Prof)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2}\b")),
]


def redact_pii(text: str | None) -> RedactionResult:
    """Remove PII from text and return a redacted version with a content hash.

    The hash is computed on the *original* text so queries can be
    deduplicated without storing the raw content.
    """
    if text is None:
        return RedactionResult(
            redacted_text="",
            content_hash=hashlib.sha256(b"").hexdigest(),
        )

    settings = get_settings()
    if not settings.pii_redaction_enabled:
        return RedactionResult(
            redacted_text=text,
            content_hash=hashlib.sha256(text.encode()).hexdigest(),
        )

    content_hash = hashlib.sha256(text.encode()).hexdigest()
    redacted = text
    entities_found: list[str] = []
    redaction_count = 0

    for entity_type, pattern in _PII_PATTERNS:
        matches = pattern.findall(redacted)
        if matches:
            entities_found.append(entity_type)
            redaction_count += len(matches)
            redacted = pattern.sub(f"[{entity_type}_REDACTED]", redacted)

    return RedactionResult(
        redacted_text=redacted,
        content_hash=content_hash,
        entities_found=entities_found,
        redaction_count=redaction_count,
    )


def hash_text(text: str | None) -> str:
    """Produce a SHA-256 hex digest of arbitrary text."""
    if text is None:
        return hashlib.sha256(b"").hexdigest()
    return hashlib.sha256(text.encode()).hexdigest()
