"""Tests for PII redaction and privacy utilities."""

from __future__ import annotations

import hashlib

from src.utils.privacy import hash_text, redact_pii


class TestRedactPii:
    def test_redact_email(self):
        result = redact_pii("Contact john.doe@example.com for details")
        assert "john.doe@example.com" not in result.redacted_text
        assert "[EMAIL_REDACTED]" in result.redacted_text
        assert "EMAIL" in result.entities_found
        assert result.redaction_count >= 1

    def test_redact_phone(self):
        result = redact_pii("Call me at (303) 555-1234")
        assert "555-1234" not in result.redacted_text
        assert "[PHONE_REDACTED]" in result.redacted_text
        assert "PHONE" in result.entities_found

    def test_redact_ssn(self):
        result = redact_pii("SSN: 123-45-6789")
        assert "123-45-6789" not in result.redacted_text
        assert "[SSN_REDACTED]" in result.redacted_text

    def test_redact_multiple_types(self):
        text = "Email: test@test.com, Phone: 555-123-4567, SSN: 111-22-3333"
        result = redact_pii(text)
        assert result.redaction_count >= 3
        assert "test@test.com" not in result.redacted_text
        assert "555-123-4567" not in result.redacted_text
        assert "111-22-3333" not in result.redacted_text

    def test_no_pii(self):
        text = "What are the parking requirements for multifamily housing?"
        result = redact_pii(text)
        assert result.redacted_text == text
        assert result.redaction_count == 0
        assert result.entities_found == []

    def test_none_input(self):
        result = redact_pii(None)
        assert result.redacted_text == ""
        assert result.content_hash == hashlib.sha256(b"").hexdigest()

    def test_hash_preserved(self):
        text = "Some query text with test@email.com"
        result = redact_pii(text)
        expected_hash = hashlib.sha256(text.encode()).hexdigest()
        assert result.content_hash == expected_hash

    def test_redact_address(self):
        result = redact_pii("Located at 123 Main Street")
        assert "[ADDRESS_REDACTED]" in result.redacted_text

    def test_redact_name_with_title(self):
        result = redact_pii("Contact Mr. John Smith for details")
        assert "[NAME_REDACTED]" in result.redacted_text


class TestHashText:
    def test_hash_returns_hex(self):
        result = hash_text("hello")
        assert len(result) == 64  # SHA-256 hex digest

    def test_hash_none(self):
        result = hash_text(None)
        assert result == hashlib.sha256(b"").hexdigest()

    def test_hash_deterministic(self):
        assert hash_text("abc") == hash_text("abc")
        assert hash_text("abc") != hash_text("def")
