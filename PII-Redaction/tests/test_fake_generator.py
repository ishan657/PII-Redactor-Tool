"""
tests/test_fake_generator.py - Unit tests for FakeGenerator.
"""

from __future__ import annotations

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from mapping import PIIMapping
from fake_generator import FakeGenerator


def _make_gen(seed: int = 42) -> FakeGenerator:
    return FakeGenerator(PIIMapping(), seed=seed)


class TestFakeGenerator:

    def test_person_returns_string(self):
        gen = _make_gen()
        fake = gen.get_or_create("John Smith", "PERSON")
        assert isinstance(fake, str) and len(fake) > 0

    def test_email_returns_email(self):
        gen = _make_gen()
        fake = gen.get_or_create("john@example.com", "EMAIL")
        assert "@" in fake

    def test_consistency(self):
        """Same original always returns same fake."""
        gen = _make_gen()
        first  = gen.get_or_create("Jane Doe", "PERSON")
        second = gen.get_or_create("Jane Doe", "PERSON")
        assert first == second

    def test_different_originals_different_fakes(self):
        gen = _make_gen()
        fake_a = gen.get_or_create("Alice Cooper", "PERSON")
        fake_b = gen.get_or_create("Bob Marley",   "PERSON")
        assert fake_a != fake_b

    def test_ssn_format(self):
        gen = _make_gen()
        fake = gen.get_or_create("123-45-6789", "SSN")
        assert isinstance(fake, str)

    def test_ipv4_format(self):
        gen = _make_gen()
        fake = gen.get_or_create("192.168.1.1", "IPv4")
        parts = fake.split(".")
        assert len(parts) == 4

    def test_aadhaar_format(self):
        gen = _make_gen()
        fake = gen.get_or_create("1234 5678 9012", "AADHAAR")
        # Should be 3 groups of 4 digits
        parts = fake.split()
        assert len(parts) == 3
        for p in parts:
            assert p.isdigit() and len(p) == 4

    def test_pan_format(self):
        gen = _make_gen()
        fake = gen.get_or_create("ABCDE1234F", "PAN")
        assert len(fake) == 10
        assert fake[:5].isalpha()
        assert fake[5:9].isdigit()
        assert fake[9].isalpha()

    def test_passport_format(self):
        gen = _make_gen()
        fake = gen.get_or_create("A1234567", "PASSPORT")
        assert isinstance(fake, str) and len(fake) >= 7

    def test_unknown_type_returns_string(self):
        gen = _make_gen()
        fake = gen.get_or_create("mystery_data", "UNKNOWN_TYPE")
        assert isinstance(fake, str)

    def test_mapping_populated(self):
        mapping = PIIMapping()
        gen = FakeGenerator(mapping, seed=1)
        gen.get_or_create("test@test.com", "EMAIL")
        assert "test@test.com" in mapping

    def test_credit_card_digits_only(self):
        gen = _make_gen()
        fake = gen.get_or_create("4111111111111111", "CREDIT_CARD")
        # Should be digits (potentially with separators)
        digits = fake.replace("-", "").replace(" ", "")
        assert digits.isdigit()

    def test_dob_format(self):
        gen = _make_gen()
        fake = gen.get_or_create("01/15/1990", "DOB")
        assert isinstance(fake, str) and len(fake) > 0

    def test_deterministic_within_instance(self):
        """The same generator always returns the same fake for the same original."""
        gen = _make_gen(seed=99)
        first  = gen.get_or_create("Alice", "PERSON")
        second = gen.get_or_create("Alice", "PERSON")
        assert first == second
