"""Tests for transcript parser."""

from __future__ import annotations

from src.ingestion.transcript_parser import (
    aggregate_topic_mentions,
    batch_parse_transcripts,
    parse_transcript,
)


class TestParseTranscript:
    def test_detects_known_topics(self, sample_transcript):
        analysis = parse_transcript(sample_transcript)
        assert "Parking Requirements" in analysis.topics_found
        assert "Height Restrictions" in analysis.topics_found

    def test_counts_mentions(self, sample_transcript):
        analysis = parse_transcript(sample_transcript)
        assert analysis.topic_mention_counts.get("Parking Requirements", 0) >= 1

    def test_includes_explicit_topics(self, sample_transcript):
        analysis = parse_transcript(sample_transcript)
        assert "Affordable Housing" in analysis.topics_found

    def test_extracts_key_phrases(self, sample_transcript):
        analysis = parse_transcript(sample_transcript)
        # Should find sentences with regulatory keywords like "require", "mandate"
        assert len(analysis.key_phrases) >= 1

    def test_empty_transcript(self):
        analysis = parse_transcript({
            "meeting_id": "empty",
            "jurisdiction": "Test",
            "date": "2026-01-01",
            "summary_text": "",
            "topics": [],
        })
        assert analysis.topics_found == []
        assert analysis.key_phrases == []

    def test_metadata_preserved(self, sample_transcript):
        analysis = parse_transcript(sample_transcript)
        assert analysis.meeting_id == "mtg-001"
        assert analysis.jurisdiction == "Denver, CO"
        assert analysis.date == "2026-01-15"


class TestBatchParseTranscripts:
    def test_batch_returns_list(self, sample_transcript):
        results = batch_parse_transcripts([sample_transcript, sample_transcript])
        assert len(results) == 2

    def test_empty_batch(self):
        assert batch_parse_transcripts([]) == []


class TestAggregateTopicMentions:
    def test_aggregation(self, sample_transcript):
        analyses = [parse_transcript(sample_transcript)] * 3
        totals = aggregate_topic_mentions(analyses)
        # Parking Requirements appears in each analysis
        assert totals.get("Parking Requirements", 0) >= 3

    def test_sorted_descending(self, sample_transcript):
        analyses = [parse_transcript(sample_transcript)]
        totals = aggregate_topic_mentions(analyses)
        counts = list(totals.values())
        assert counts == sorted(counts, reverse=True)
