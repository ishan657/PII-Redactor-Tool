"""
utils.py - Shared utility helpers for PII Redaction Tool.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any


def normalise_whitespace(text: str) -> str:
    """Collapse consecutive whitespace characters to a single space.

    Args:
        text: Input string.

    Returns:
        Cleaned string with normalised whitespace.
    """
    return re.sub(r"\s+", " ", text).strip()


def normalise_text(text: str) -> str:
    """Apply Unicode NFC normalisation and strip leading/trailing whitespace.

    Useful when comparing PII values found in different parts of a document
    that may have different Unicode representations.

    Args:
        text: Raw string.

    Returns:
        NFC-normalised, stripped string.
    """
    return unicodedata.normalize("NFC", text).strip()


def deduplicate_spans(
    spans: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Remove overlapping or duplicate detected spans.

    Spans must be dicts with at least ``start`` and ``end`` integer keys.
    The function keeps the *longest* span when two overlap.

    Algorithm:
        1. Sort by start position, then by length descending.
        2. Walk the sorted list; skip any span whose start is inside the
           current *running window*.

    Args:
        spans: List of span dicts, each with ``start``, ``end``, and any
               additional metadata.

    Returns:
        Deduplicated list of spans sorted by ``start`` ascending.
    """
    if not spans:
        return []

    # Sort: earlier start first, longer span first on tie
    sorted_spans = sorted(spans, key=lambda s: (s["start"], -(s["end"] - s["start"])))

    result: list[dict[str, Any]] = []
    last_end: int = -1

    for span in sorted_spans:
        if span["start"] >= last_end:
            result.append(span)
            last_end = span["end"]

    return result


def sort_by_length_desc(spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort spans from longest to shortest match text.

    Longer matches must be replaced first to avoid partial substitutions.

    Args:
        spans: List of span dicts with ``text`` key.

    Returns:
        Spans sorted by ``len(text)`` descending.
    """
    return sorted(spans, key=lambda s: len(s.get("text", "")), reverse=True)


def truncate(text: str, max_len: int = 80) -> str:
    """Return a truncated representation of *text* for log messages.

    Args:
        text:    Input string.
        max_len: Maximum length before truncation (default 80).

    Returns:
        Original text or ``text[:max_len] + "…"`` if it exceeds *max_len*.
    """
    return text if len(text) <= max_len else text[:max_len] + "…"


def merge_span_lists(*lists: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge multiple span lists and deduplicate overlapping entries.

    Args:
        *lists: Variable number of span lists.

    Returns:
        Single deduplicated, sorted span list.
    """
    combined: list[dict[str, Any]] = []
    for lst in lists:
        combined.extend(lst)
    return deduplicate_spans(combined)
