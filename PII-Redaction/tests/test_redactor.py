"""
tests/test_redactor.py - Unit tests for the Redactor class.
"""

from __future__ import annotations

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import patch, MagicMock
import pytest

from mapping import PIIMapping
from fake_generator import FakeGenerator
from redactor import Redactor, _match_case


def _make_redactor() -> Redactor:
    mapping   = PIIMapping()
    generator = FakeGenerator(mapping, seed=42)
    return Redactor(mapping, generator)


class TestRedactor:

    @patch("redactor.detect_all")
    def test_empty_text_unchanged(self, mock_detect):
        mock_detect.return_value = []
        r = _make_redactor()
        result, spans = r.redact("")
        assert result == ""
        assert spans == []

    @patch("redactor.detect_all")
    def test_no_pii_unchanged(self, mock_detect):
        mock_detect.return_value = []
        r = _make_redactor()
        text = "No PII here."
        result, _ = r.redact(text)
        assert result == text

    @patch("redactor.detect_all")
    def test_single_pii_replaced(self, mock_detect):
        mock_detect.return_value = [
            {"start": 7, "end": 23, "text": "test@example.com", "type": "EMAIL", "score": 0.9},
        ]
        r = _make_redactor()
        result, spans = r.redact("Email: test@example.com")
        assert "test@example.com" not in result
        assert len(spans) == 1

    @patch("redactor.detect_all")
    def test_consistency_same_original(self, mock_detect):
        """Same original PII should always become the same fake."""
        mock_detect.return_value = [
            {"start": 0, "end": 10, "text": "John Smith", "type": "PERSON", "score": 0.9},
        ]
        r = _make_redactor()
        result1, _ = r.redact("John Smith")
        mock_detect.return_value = [
            {"start": 6, "end": 16, "text": "John Smith", "type": "PERSON", "score": 0.9},
        ]
        result2, _ = r.redact("Hello John Smith")
        # Extract the replacement from both results
        fake1 = result1.strip()
        fake2 = result2.replace("Hello ", "").strip()
        assert fake1 == fake2

    @patch("redactor.detect_all")
    def test_multiple_pii_all_replaced(self, mock_detect):
        text = "John Smith john@example.com 123-45-6789"
        mock_detect.return_value = [
            {"start": 0,  "end": 10, "text": "John Smith",      "type": "PERSON", "score": 0.9},
            {"start": 11, "end": 27, "text": "john@example.com","type": "EMAIL",  "score": 0.9},
            {"start": 28, "end": 39, "text": "123-45-6789",     "type": "SSN",    "score": 0.9},
        ]
        r = _make_redactor()
        result, spans = r.redact(text)
        assert "John Smith" not in result
        assert "john@example.com" not in result
        assert "123-45-6789" not in result
        assert len(spans) == 3

    @patch("redactor.detect_all")
    def test_total_detected_increments(self, mock_detect):
        mock_detect.return_value = [
            {"start": 0, "end": 5, "text": "Alice", "type": "PERSON", "score": 0.8},
        ]
        r = _make_redactor()
        r.redact("Alice went to the store")
        assert r.total_detected == 1

    @patch("redactor.detect_all")
    def test_total_replaced_increments(self, mock_detect):
        mock_detect.return_value = [
            {"start": 0, "end": 5, "text": "Alice", "type": "PERSON", "score": 0.8},
        ]
        r = _make_redactor()
        r.redact("Alice went to the store")
        assert r.total_replaced == 1

    @patch("redactor.detect_all")
    def test_whitespace_only_unchanged(self, mock_detect):
        r = _make_redactor()
        result, spans = r.redact("   ")
        assert result == "   "
        assert spans == []

    @patch("redactor.detect_all")
    def test_replacement_case_preserved(self, mock_detect):
        """redact_preserving_case should uppercase the fake for ALL-CAPS originals."""
        mock_detect.return_value = [
            {"start": 0, "end": 10, "text": "JOHN SMITH", "type": "PERSON", "score": 0.9},
        ]
        r = _make_redactor()
        result, _ = r.redact_preserving_case("JOHN SMITH")
        # Result should be uppercase since original was all caps
        assert result == result.upper()


class TestMatchCase:

    def test_upper(self):
        assert _match_case("HELLO", "world") == "WORLD"

    def test_title(self):
        assert _match_case("Hello", "test case") == "Test Case"

    def test_lower(self):
        assert _match_case("hello", "WORLD") == "world"

    def test_mixed_passthrough(self):
        result = _match_case("hElLo", "World")
        # Mixed case: returns replacement unchanged
        assert result == "World"
