"""
detectors.py - PII detection pipeline combining Regex, spaCy NER, and
Microsoft Presidio.

Each detector returns a list of span dicts:
    {
        "start": int,    # character offset in the source string
        "end":   int,    # exclusive character offset
        "text":  str,    # matched text
        "type":  str,    # normalised PII type label
        "score": float,  # confidence 0.0–1.0
    }

The public :func:`detect_all` function merges and deduplicates results from
all three detectors.
"""

from __future__ import annotations

import re
from typing import Any, Optional

import spacy
from presidio_analyzer import AnalyzerEngine, RecognizerResult

from config import (
    ENTITY_STOPWORDS,
    MIN_ENTITY_LENGTH,
    PRESIDIO_ENTITIES,
    PRESIDIO_LANGUAGE,
    PRESIDIO_MIN_SCORE,
    REGEX_PATTERNS,
    SPACY_MODEL,
    SPACY_PII_LABELS,
)
from logger import get_logger
from utils import deduplicate_spans, merge_span_lists

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Lazy-loaded singletons (avoid loading on import in unit tests that mock them)
# ---------------------------------------------------------------------------
_nlp: Optional[spacy.language.Language] = None
_presidio: Optional[AnalyzerEngine] = None


def _get_nlp() -> spacy.language.Language:
    global _nlp
    if _nlp is None:
        log.info("Loading spaCy model %r …", SPACY_MODEL)
        try:
            _nlp = spacy.load(SPACY_MODEL)
        except OSError:
            log.warning(
                "Model %r not found; falling back to en_core_web_sm", SPACY_MODEL
            )
            _nlp = spacy.load("en_core_web_sm")
    return _nlp


def _get_presidio() -> AnalyzerEngine:
    global _presidio
    if _presidio is None:
        log.info("Initialising Presidio AnalyzerEngine …")
        _presidio = AnalyzerEngine()
    return _presidio


# ---------------------------------------------------------------------------
# Individual detectors
# ---------------------------------------------------------------------------


def detect_with_regex(text: str) -> list[dict[str, Any]]:
    """Run all compiled regex patterns against *text*.

    Args:
        text: Plain text to scan.

    Returns:
        List of span dicts with ``type`` set to the pattern name.
    """
    spans: list[dict[str, Any]] = []
    for pii_type, pattern in REGEX_PATTERNS.items():
        for match in re.finditer(pattern, text, re.IGNORECASE):
            spans.append(
                {
                    "start": match.start(),
                    "end": match.end(),
                    "text": match.group(),
                    "type": pii_type,
                    "score": 0.85,
                }
            )
    log.debug("Regex found %d raw spans", len(spans))
    return spans


def _is_false_positive(text: str) -> bool:
    """Return True if *text* is a likely false-positive (stopword or too short).

    Applied only to NER-based spans (spaCy / Presidio), not to regex hits,
    because regex patterns are already precise and anchored.

    Args:
        text: The candidate entity text as extracted from the document.

    Returns:
        ``True`` if the span should be suppressed.
    """
    stripped = text.strip()
    if len(stripped) < MIN_ENTITY_LENGTH:
        return True
    if stripped.lower() in ENTITY_STOPWORDS:
        return True
    return False


def detect_with_spacy(text: str) -> list[dict[str, Any]]:
    """Run spaCy NER on *text* and keep entities with PII labels.

    Args:
        text: Plain text to scan.

    Returns:
        List of span dicts with ``type`` set to the spaCy entity label.
    """
    nlp = _get_nlp()
    doc = nlp(text)
    spans: list[dict[str, Any]] = []
    for ent in doc.ents:
        if ent.label_ in SPACY_PII_LABELS and not _is_false_positive(ent.text):
            spans.append(
                {
                    "start": ent.start_char,
                    "end": ent.end_char,
                    "text": ent.text,
                    "type": ent.label_,
                    "score": 0.75,
                }
            )
    log.debug("spaCy found %d raw spans", len(spans))
    return spans


def detect_with_presidio(text: str) -> list[dict[str, Any]]:
    """Run Presidio Analyzer on *text* and filter by entity type and score.

    Args:
        text: Plain text to scan.

    Returns:
        List of span dicts with ``type`` set to the Presidio entity type.
    """
    analyzer = _get_presidio()
    try:
        results: list[RecognizerResult] = analyzer.analyze(
            text=text,
            language=PRESIDIO_LANGUAGE,
            entities=PRESIDIO_ENTITIES,
            allow_list=None,
        )
    except Exception as exc:  # pragma: no cover
        log.error("Presidio failed: %s", exc)
        return []

    spans: list[dict[str, Any]] = []
    for r in results:
        span_text = text[r.start:r.end]
        if r.score >= PRESIDIO_MIN_SCORE and not _is_false_positive(span_text):
            spans.append(
                {
                    "start": r.start,
                    "end": r.end,
                    "text": span_text,
                    "type": r.entity_type,
                    "score": r.score,
                }
            )
    log.debug("Presidio found %d raw spans (min score %.2f)", len(spans), PRESIDIO_MIN_SCORE)
    return spans


# ---------------------------------------------------------------------------
# Combined public API
# ---------------------------------------------------------------------------


def detect_all(text: str) -> list[dict[str, Any]]:
    """Detect PII using all three strategies, merge, and deduplicate.

    Merging order (highest confidence wins on overlap):
    1. Presidio results (highest trust)
    2. spaCy results
    3. Regex results

    After merging, overlapping spans are resolved by :func:`~utils.deduplicate_spans`,
    which keeps the *longest* span at each position.

    Args:
        text: Plain text extracted from a document paragraph or cell.

    Returns:
        Sorted, deduplicated list of PII span dicts.
    """
    regex_spans = detect_with_regex(text)
    spacy_spans = detect_with_spacy(text)
    presidio_spans = detect_with_presidio(text)

    merged = merge_span_lists(presidio_spans, spacy_spans, regex_spans)
    log.debug("Total unique spans after merge: %d", len(merged))
    return merged
