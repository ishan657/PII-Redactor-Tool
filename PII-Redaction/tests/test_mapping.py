"""
tests/test_mapping.py - Unit tests for PIIMapping.
"""

from __future__ import annotations

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from mapping import PIIMapping


class TestPIIMapping:

    def test_register_and_get(self):
        m = PIIMapping()
        result = m.register("John Smith", "Michael Johnson")
        assert result == "Michael Johnson"
        assert m.get_fake("John Smith") == "Michael Johnson"

    def test_same_original_same_fake(self):
        m = PIIMapping()
        m.register("John Smith", "Alice Brown")
        # Second register with same original should return existing fake
        result = m.register("John Smith", "Bob Davis")
        assert result == "Alice Brown"

    def test_collision_raises(self):
        m = PIIMapping()
        m.register("John Smith", "Alice Brown")
        with pytest.raises(ValueError):
            m.register("Jane Doe", "Alice Brown")

    def test_contains(self):
        m = PIIMapping()
        m.register("test@test.com", "fake@fake.com")
        assert "test@test.com" in m
        assert "nobody@nowhere.com" not in m

    def test_len(self):
        m = PIIMapping()
        assert len(m) == 0
        m.register("a", "x")
        assert len(m) == 1
        m.register("b", "y")
        assert len(m) == 2

    def test_items(self):
        m = PIIMapping()
        m.register("john@x.com", "fake@y.com")
        pairs = dict(m.items())
        assert pairs == {"john@x.com": "fake@y.com"}

    def test_to_dict(self):
        m = PIIMapping()
        m.register("123-45-6789", "987-65-4321")
        d = m.to_dict()
        assert isinstance(d, dict)
        assert d["123-45-6789"] == "987-65-4321"

    def test_get_fake_missing_returns_none(self):
        m = PIIMapping()
        assert m.get_fake("nobody") is None

    def test_multiple_originals_unique_fakes(self):
        m = PIIMapping()
        m.register("Alice", "X1")
        m.register("Bob",   "X2")
        fakes = {v for _, v in m.items()}
        assert len(fakes) == 2
