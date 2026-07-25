"""
tests/test_detectors.py - Unit tests for the detection pipeline.

Covers regex patterns, spaCy NER (mocked), Presidio (mocked), and the
combined detect_all function.
"""

from __future__ import annotations

import re
from unittest.mock import MagicMock, patch

import pytest

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from detectors import detect_with_regex, detect_with_spacy, detect_with_presidio, detect_all


# ---------------------------------------------------------------------------
# Regex detector tests
# ---------------------------------------------------------------------------

class TestRegexDetector:
    """Tests for detect_with_regex."""

    def test_email_detected(self):
        spans = detect_with_regex("Contact john.doe@example.com for info.")
        types = [s["type"] for s in spans]
        assert "EMAIL" in types

    def test_phone_us_detected(self):
        spans = detect_with_regex("Call us at (800) 555-1234 anytime.")
        types = [s["type"] for s in spans]
        assert "PHONE" in types

    def test_ssn_detected(self):
        spans = detect_with_regex("SSN: 123-45-6789")
        types = [s["type"] for s in spans]
        assert "SSN" in types

    def test_credit_card_visa(self):
        spans = detect_with_regex("Card: 4111111111111111")
        types = [s["type"] for s in spans]
        assert "CREDIT_CARD" in types

    def test_ipv4_detected(self):
        spans = detect_with_regex("Server IP is 192.168.1.100.")
        types = [s["type"] for s in spans]
        assert "IPv4" in types

    def test_ipv6_detected(self):
        text = "IPv6: 2001:0db8:85a3:0000:0000:8a2e:0370:7334"
        spans = detect_with_regex(text)
        types = [s["type"] for s in spans]
        assert "IPv6" in types

    def test_aadhaar_detected(self):
        spans = detect_with_regex("Aadhaar: 1234 5678 9012")
        types = [s["type"] for s in spans]
        assert "AADHAAR" in types

    def test_pan_detected(self):
        spans = detect_with_regex("PAN: ABCDE1234F")
        types = [s["type"] for s in spans]
        assert "PAN" in types

    def test_passport_detected(self):
        spans = detect_with_regex("Passport No: A1234567")
        types = [s["type"] for s in spans]
        assert "PASSPORT" in types

    def test_postal_code_detected(self):
        spans = detect_with_regex("ZIP: 90210")
        types = [s["type"] for s in spans]
        assert "POSTAL_CODE" in types

    def test_dob_slash_format(self):
        spans = detect_with_regex("DOB: 01/15/1990")
        types = [s["type"] for s in spans]
        assert "DOB" in types

    def test_no_false_positive_on_clean_text(self):
        spans = detect_with_regex("The quick brown fox jumps over the lazy dog.")
        # No strong PII pattern should match
        pii_types = [s["type"] for s in spans if s["type"] not in ("POSTAL_CODE",)]
        assert pii_types == []

    def test_span_positions_correct(self):
        text = "Email: test@example.com end"
        spans = detect_with_regex(text)
        email_spans = [s for s in spans if s["type"] == "EMAIL"]
        assert len(email_spans) >= 1
        s = email_spans[0]
        assert text[s["start"]:s["end"]] == s["text"]

    def test_multiple_pii_in_one_string(self):
        text = "Name: John, SSN: 234-56-7890, Email: j@test.com"
        spans = detect_with_regex(text)
        types = {s["type"] for s in spans}
        assert "SSN" in types
        assert "EMAIL" in types

    def test_returns_list_of_dicts(self):
        spans = detect_with_regex("test@test.com")
        assert isinstance(spans, list)
        for s in spans:
            assert "start" in s and "end" in s and "text" in s and "type" in s

    def test_score_in_range(self):
        spans = detect_with_regex("test@example.com")
        for s in spans:
            assert 0.0 <= s["score"] <= 1.0


# ---------------------------------------------------------------------------
# spaCy detector tests (mocked)
# ---------------------------------------------------------------------------

class TestSpacyDetector:
    """Tests for detect_with_spacy using mocked spaCy."""

    def _mock_ent(self, text: str, label: str, start: int):
        ent = MagicMock()
        ent.text = text
        ent.label_ = label
        ent.start_char = start
        ent.end_char = start + len(text)
        return ent

    def _make_doc(self, entities):
        doc = MagicMock()
        doc.ents = entities
        return doc

    @patch("detectors._get_nlp")
    def test_person_entity_detected(self, mock_get_nlp):
        nlp = MagicMock()
        ent = self._mock_ent("John Smith", "PERSON", 5)
        nlp.return_value = self._make_doc([ent])
        mock_get_nlp.return_value = nlp

        spans = detect_with_spacy("Name: John Smith")
        types = [s["type"] for s in spans]
        assert "PERSON" in types

    @patch("detectors._get_nlp")
    def test_org_entity_detected(self, mock_get_nlp):
        nlp = MagicMock()
        ent = self._mock_ent("Acme Corp", "ORG", 0)
        nlp.return_value = self._make_doc([ent])
        mock_get_nlp.return_value = nlp

        spans = detect_with_spacy("Acme Corp is a company.")
        types = [s["type"] for s in spans]
        assert "ORG" in types

    @patch("detectors._get_nlp")
    def test_non_pii_labels_filtered(self, mock_get_nlp):
        nlp = MagicMock()
        ent = self._mock_ent("100", "CARDINAL", 0)
        nlp.return_value = self._make_doc([ent])
        mock_get_nlp.return_value = nlp

        spans = detect_with_spacy("100 items.")
        assert spans == []

    @patch("detectors._get_nlp")
    def test_empty_text_returns_empty(self, mock_get_nlp):
        nlp = MagicMock()
        nlp.return_value = self._make_doc([])
        mock_get_nlp.return_value = nlp

        spans = detect_with_spacy("")
        assert spans == []


# ---------------------------------------------------------------------------
# Presidio detector tests (mocked)
# ---------------------------------------------------------------------------

class TestPresidioDetector:
    """Tests for detect_with_presidio using mocked Presidio."""

    def _make_result(self, entity_type: str, start: int, end: int, score: float, text: str):
        r = MagicMock()
        r.entity_type = entity_type
        r.start = start
        r.end = end
        r.score = score
        return r

    @patch("detectors._get_presidio")
    def test_email_address_detected(self, mock_get_presidio):
        analyzer = MagicMock()
        text = "Email: user@example.com"
        r = self._make_result("EMAIL_ADDRESS", 7, 23, 0.85, text[7:23])
        analyzer.analyze.return_value = [r]
        mock_get_presidio.return_value = analyzer

        spans = detect_with_presidio(text)
        assert any(s["type"] == "EMAIL_ADDRESS" for s in spans)

    @patch("detectors._get_presidio")
    def test_low_score_filtered(self, mock_get_presidio):
        analyzer = MagicMock()
        text = "something"
        r = self._make_result("PERSON", 0, 9, 0.1, text)
        analyzer.analyze.return_value = [r]
        mock_get_presidio.return_value = analyzer

        spans = detect_with_presidio(text)
        assert spans == []

    @patch("detectors._get_presidio")
    def test_presidio_exception_returns_empty(self, mock_get_presidio):
        analyzer = MagicMock()
        analyzer.analyze.side_effect = RuntimeError("Presidio down")
        mock_get_presidio.return_value = analyzer

        spans = detect_with_presidio("test@example.com")
        assert spans == []


# ---------------------------------------------------------------------------
# Combined detect_all tests
# ---------------------------------------------------------------------------

class TestDetectAll:
    """Integration tests for detect_all (mocking sub-detectors)."""

    @patch("detectors.detect_with_presidio", return_value=[])
    @patch("detectors.detect_with_spacy",    return_value=[])
    @patch("detectors.detect_with_regex")
    def test_detect_all_merges_results(self, mock_regex, mock_spacy, mock_presidio):
        mock_regex.return_value = [
            {"start": 0, "end": 16, "text": "test@example.com", "type": "EMAIL", "score": 0.85},
        ]
        spans = detect_all("test@example.com")
        assert len(spans) >= 1

    @patch("detectors.detect_with_presidio", return_value=[])
    @patch("detectors.detect_with_spacy",    return_value=[])
    @patch("detectors.detect_with_regex",    return_value=[])
    def test_detect_all_empty_text(self, *_):
        spans = detect_all("")
        assert spans == []

    @patch("detectors.detect_with_presidio")
    @patch("detectors.detect_with_spacy",    return_value=[])
    @patch("detectors.detect_with_regex",    return_value=[])
    def test_overlapping_spans_deduplicated(self, mock_regex, mock_spacy, mock_presidio):
        # Overlapping: [0,10) and [2,8) – keep the longer one
        mock_presidio.return_value = [
            {"start": 0, "end": 10, "text": "John Smith", "type": "PERSON", "score": 0.9},
            {"start": 2, "end": 8,  "text": "hn Smi",    "type": "PERSON", "score": 0.6},
        ]
        spans = detect_all("John Smith was here")
        # Only one of the overlapping spans should survive
        texts = [s["text"] for s in spans]
        assert "John Smith" in texts
        # The shorter overlapping one should be removed
        assert "hn Smi" not in texts
