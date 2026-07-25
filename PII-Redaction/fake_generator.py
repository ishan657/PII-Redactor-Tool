"""
fake_generator.py - Generate realistic fake replacements for each PII type.

All generation goes through :class:`FakeGenerator`, which wraps the ``Faker``
library and ensures collision-free, consistent replacements via
:class:`~mapping.PIIMapping`.
"""

from __future__ import annotations

import random
import string
from typing import Optional

from faker import Faker

from config import FAKER_LOCALE
from mapping import PIIMapping
from logger import get_logger

log = get_logger(__name__)

# Maximum retries before giving up on finding a collision-free fake value
_MAX_RETRIES = 50


class FakeGenerator:
    """Produce realistic, consistent fake values for detected PII.

    Args:
        mapping: Shared :class:`~mapping.PIIMapping` instance.  Pass the same
                 object to every component that needs to generate or look up
                 fakes so all modules share state.
        locale:  Faker locale string (default from ``config.FAKER_LOCALE``).
        seed:    Optional RNG seed for deterministic output in tests.
    """

    def __init__(
        self,
        mapping: PIIMapping,
        locale: str = FAKER_LOCALE,
        seed: Optional[int] = None,
    ) -> None:
        self._mapping = mapping
        self._fake = Faker(locale)
        if seed is not None:
            Faker.seed(seed)
            random.seed(seed)

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def get_or_create(self, original: str, pii_type: str) -> str:
        """Return the fake replacement for *original*, creating it if needed.

        Args:
            original: The raw PII string extracted from the document.
            pii_type: Normalised label such as ``"PERSON"``, ``"EMAIL"``, …

        Returns:
            A consistent fake replacement string.
        """
        # Fast path – already mapped
        if original in self._mapping:
            return self._mapping.get_fake(original)  # type: ignore[return-value]

        fake_value = self._generate(original, pii_type)
        log.debug("Mapped %r → %r [%s]", original, fake_value, pii_type)
        return fake_value

    # ------------------------------------------------------------------
    # Internal generator dispatcher
    # ------------------------------------------------------------------

    def _generate(self, original: str, pii_type: str) -> str:
        """Dispatch to the correct generator and register the result.

        Retries up to ``_MAX_RETRIES`` times on fake-value collision.
        """
        generators = {
            "PERSON":       self._fake_person,
            "EMAIL":        self._fake_email,
            "EMAIL_ADDRESS": self._fake_email,
            "PHONE":        self._fake_phone,
            "PHONE_NUMBER": self._fake_phone,
            "ORG":          self._fake_company,
            "ORGANIZATION": self._fake_company,
            "GPE":          self._fake_city,
            "LOC":          self._fake_city,
            "LOCATION":     self._fake_city,
            "FAC":          self._fake_city,
            "SSN":          self._fake_ssn,
            "US_SSN":       self._fake_ssn,
            "CREDIT_CARD":  self._fake_credit_card,
            "DOB":          self._fake_dob,
            "DATE_TIME":    self._fake_dob,
            "IPv4":         self._fake_ipv4,
            "IPv6":         self._fake_ipv6,
            "IP_ADDRESS":   self._fake_ipv4,
            "AADHAAR":      self._fake_aadhaar,
            "IN_AADHAAR":   self._fake_aadhaar,
            "PAN":          self._fake_pan,
            "IN_PAN":       self._fake_pan,
            "PASSPORT":     self._fake_passport,
            "US_PASSPORT":  self._fake_passport,
            "POSTAL_CODE":  self._fake_postal,
        }

        generator = generators.get(pii_type, self._fake_generic)

        for attempt in range(_MAX_RETRIES):
            candidate = generator()
            try:
                return self._mapping.register(original, candidate)
            except ValueError:
                # Collision – try again
                log.debug(
                    "Collision attempt %d for %r (%s)", attempt + 1, original, pii_type
                )

        # Fallback: append random suffix to break collision
        fallback = generator() + "_" + "".join(random.choices(string.ascii_lowercase, k=4))
        return self._mapping.register(original, fallback)

    # ------------------------------------------------------------------
    # Per-type generators
    # ------------------------------------------------------------------

    def _fake_person(self) -> str:
        return self._fake.name()

    def _fake_email(self) -> str:
        return self._fake.email()

    def _fake_phone(self) -> str:
        return self._fake.phone_number()

    def _fake_company(self) -> str:
        return self._fake.company()

    def _fake_city(self) -> str:
        return self._fake.city()

    def _fake_ssn(self) -> str:
        return self._fake.ssn()

    def _fake_credit_card(self) -> str:
        return self._fake.credit_card_number(card_type=None)

    def _fake_dob(self) -> str:
        return self._fake.date_of_birth(
            minimum_age=18, maximum_age=80
        ).strftime("%m/%d/%Y")

    def _fake_ipv4(self) -> str:
        return self._fake.ipv4_private()

    def _fake_ipv6(self) -> str:
        return self._fake.ipv6()

    def _fake_aadhaar(self) -> str:
        """Generate a fake 12-digit Aadhaar number (space-separated groups)."""
        return " ".join(
            "".join(random.choices(string.digits, k=4)) for _ in range(3)
        )

    def _fake_pan(self) -> str:
        """Generate a fake Indian PAN number (AAAAA9999A format)."""
        letters = string.ascii_uppercase
        return (
            "".join(random.choices(letters, k=5))
            + "".join(random.choices(string.digits, k=4))
            + random.choice(letters)
        )

    def _fake_passport(self) -> str:
        """Generate a fake passport number."""
        letters = string.ascii_uppercase
        return random.choice(letters) + "".join(random.choices(string.digits, k=7))

    def _fake_postal(self) -> str:
        return self._fake.postcode()

    def _fake_generic(self) -> str:
        """Fallback for unmapped types."""
        return "[REDACTED]"
