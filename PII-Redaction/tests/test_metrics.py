"""
tests/test_metrics.py - Unit tests for the metrics module.
"""

from __future__ import annotations

import json
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from pathlib import Path

from metrics import compute_metrics, save_metrics, PIIMetrics, _normalise_type


class TestComputeMetrics:

    def _span(self, text: str, pii_type: str) -> dict:
        return {"text": text, "type": pii_type}

    def test_perfect_match(self):
        gold = [self._span("john@x.com", "EMAIL")]
        detected = [self._span("john@x.com", "EMAIL")]
        m = compute_metrics(detected, gold)
        assert m.true_positives == 1
        assert m.false_positives == 0
        assert m.false_negatives == 0
        assert m.precision == 1.0
        assert m.recall == 1.0
        assert m.f1_score == 1.0

    def test_all_missed(self):
        gold = [self._span("john@x.com", "EMAIL")]
        detected = []
        m = compute_metrics(detected, gold)
        assert m.false_negatives == 1
        assert m.recall == 0.0

    def test_all_false_positives(self):
        gold = []
        detected = [self._span("fake@x.com", "EMAIL")]
        m = compute_metrics(detected, gold)
        assert m.false_positives == 1
        assert m.precision == 0.0

    def test_partial_match(self):
        gold = [
            self._span("john@x.com", "EMAIL"),
            self._span("Jane Doe",   "PERSON"),
        ]
        detected = [self._span("john@x.com", "EMAIL")]
        m = compute_metrics(detected, gold)
        assert m.true_positives == 1
        assert m.false_negatives == 1
        assert 0.0 < m.recall < 1.0

    def test_case_insensitive_matching(self):
        gold = [self._span("John Smith", "PERSON")]
        detected = [self._span("john smith", "PERSON")]
        m = compute_metrics(detected, gold)
        assert m.true_positives == 1

    def test_f1_harmonic_mean(self):
        gold = [self._span("a", "PERSON"), self._span("b", "PERSON"), self._span("c", "PERSON")]
        detected = [self._span("a", "PERSON"), self._span("d", "PERSON")]
        m = compute_metrics(detected, gold)
        # Manual: TP=1, FP=1, FN=2
        expected_p = 1 / 2
        expected_r = 1 / 3
        expected_f1 = 2 * expected_p * expected_r / (expected_p + expected_r)
        assert abs(m.f1_score - round(expected_f1, 4)) < 0.001

    def test_by_type_populated(self):
        gold = [self._span("j@x.com", "EMAIL"), self._span("Alice", "PERSON")]
        detected = [self._span("j@x.com", "EMAIL")]
        m = compute_metrics(detected, gold)
        assert "EMAIL" in m.by_type
        assert "PERSON" in m.by_type

    def test_empty_inputs(self):
        m = compute_metrics([], [])
        assert m.true_positives == 0
        assert m.precision == 0.0
        assert m.recall == 0.0


class TestSaveMetrics:

    def test_saves_valid_json(self, tmp_path):
        m = PIIMetrics(true_positives=5, false_positives=1, false_negatives=2,
                       precision=0.833, recall=0.714, f1_score=0.769, accuracy=0.625)
        out = tmp_path / "metrics.json"
        save_metrics(m, out)
        assert out.exists()
        with out.open() as fh:
            data = json.load(fh)
        assert data["true_positives"] == 5
        assert data["precision"] == 0.833


class TestNormaliseType:

    def test_email_address_normalised(self):
        assert _normalise_type("EMAIL_ADDRESS") == "EMAIL"

    def test_phone_number_normalised(self):
        assert _normalise_type("PHONE_NUMBER") == "PHONE"

    def test_unknown_passthrough(self):
        assert _normalise_type("MY_CUSTOM") == "MY_CUSTOM"

    def test_ipv4_normalised(self):
        assert _normalise_type("IPv4") == "IP"
