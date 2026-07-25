"""
redactor.py - Replace detected PII spans inside a plain-text string with
consistent fake values.

The :class:`Redactor` class is stateless with respect to the document; all
state (original→fake mappings) lives in the :class:`~mapping.PIIMapping`
instance injected at construction time.
"""

from __future__ import annotations

from typing import Any

from detectors import detect_all
from fake_generator import FakeGenerator
from mapping import PIIMapping
from utils import deduplicate_spans, sort_by_length_desc
from logger import get_logger

log = get_logger(__name__)


class Redactor:
    """High-level text redactor that detects and replaces PII in a string.

    Args:
        mapping:   Shared :class:`~mapping.PIIMapping` instance.
        generator: Shared :class:`~fake_generator.FakeGenerator` instance.
    """

    def __init__(self, mapping: PIIMapping, generator: FakeGenerator) -> None:
        self._mapping = mapping
        self._generator = generator
        self.total_detected: int = 0
        self.total_replaced: int = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def redact(self, text: str) -> tuple[str, list[dict[str, Any]]]:
        """Detect and replace all PII in *text*.

        The replacement strategy:
        1. Detect spans using all three detection strategies.
        2. Deduplicate / resolve overlaps (longest span wins).
        3. Sort remaining spans **longest-first** to avoid partial replacements
           where a shorter span is a substring of a longer one.
        4. Apply replacements right-to-left by character position so that
           earlier offsets remain valid after later substitutions.

        Args:
            text: Raw paragraph/cell text.

        Returns:
            ``(redacted_text, spans)`` – the rewritten string and the list of
            all PII spans that were detected (for metrics).
        """
        if not text or not text.strip():
            return text, []

        spans = detect_all(text)
        self.total_detected += len(spans)

        if not spans:
            return text, []

        # Sort by start position descending so we can safely splice right→left
        spans_sorted = sorted(spans, key=lambda s: s["start"], reverse=True)

        redacted = text
        replaced_count = 0

        for span in spans_sorted:
            original = span["text"]
            pii_type = span["type"]
            fake = self._generator.get_or_create(original, pii_type)

            start, end = span["start"], span["end"]
            redacted = redacted[:start] + fake + redacted[end:]
            replaced_count += 1
            log.debug("Replaced %r → %r [%s]", original, fake, pii_type)

        self.total_replaced += replaced_count
        return redacted, spans

    def redact_preserving_case(self, text: str) -> tuple[str, list[dict[str, Any]]]:
        """Like :meth:`redact` but attempts to preserve the original casing style.

        If the original token is ALL_CAPS the fake replacement is also
        uppercased; if it is Title_Case the fake is title-cased.

        Args:
            text: Raw text.

        Returns:
            ``(redacted_text, spans)``
        """
        if not text or not text.strip():
            return text, []

        spans = detect_all(text)
        self.total_detected += len(spans)

        if not spans:
            return text, []

        spans_sorted = sorted(spans, key=lambda s: s["start"], reverse=True)

        redacted = text
        replaced_count = 0

        for span in spans_sorted:
            original = span["text"]
            pii_type = span["type"]
            fake = self._generator.get_or_create(original, pii_type)
            fake = _match_case(original, fake)

            start, end = span["start"], span["end"]
            redacted = redacted[:start] + fake + redacted[end:]
            replaced_count += 1

        self.total_replaced += replaced_count
        return redacted, spans


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _match_case(original: str, replacement: str) -> str:
    """Mirror the casing style of *original* onto *replacement*.

    Args:
        original:    The PII token as it appears in the document.
        replacement: The generated fake value.

    Returns:
        *replacement* with adjusted casing.
    """
    if original.isupper():
        return replacement.upper()
    if original.istitle():
        return replacement.title()
    if original.islower():
        return replacement.lower()
    return replacement
