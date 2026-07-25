"""
metrics.py - Compute PII detection metrics (Precision, Recall, F1, etc.)

Metrics are computed by comparing the set of detected spans against a
gold-standard set of annotated spans.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional


@dataclass
class PIIMetrics:
    """Container for all evaluation metrics.

    Attributes:
        true_positives:  Correctly detected PII spans.
        false_positives: Spans detected but not in gold standard.
        false_negatives: Gold-standard spans the tool missed.
        precision:       TP / (TP + FP)
        recall:          TP / (TP + FN)
        f1_score:        Harmonic mean of Precision and Recall.
        accuracy:        TP / (TP + FP + FN)  (a.k.a. Jaccard index for spans)
        by_type:         Per-entity-type breakdown.
    """

    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0
    accuracy: float = 0.0
    by_type: dict[str, dict[str, Any]] = field(default_factory=dict)


def compute_metrics(
    detected: list[dict[str, Any]],
    gold: list[dict[str, Any]],
) -> PIIMetrics:
    """Compute detection metrics by comparing *detected* against *gold*.

    Matching is performed on the ``text`` field (case-insensitive) and the
    ``type`` field.  Position-based matching is not used because the same
    entity may appear at different offsets across documents.

    Args:
        detected: List of detected span dicts (``text``, ``type``).
        gold:     List of gold-standard span dicts (``text``, ``type``).

    Returns:
        A populated :class:`PIIMetrics` instance.
    """
    def _key(span: dict[str, Any]) -> tuple[str, str]:
        return (span["text"].strip().lower(), _normalise_type(span["type"]))

    detected_set = {_key(s) for s in detected}
    gold_set = {_key(s) for s in gold}

    tp = len(detected_set & gold_set)
    fp = len(detected_set - gold_set)
    fn = len(gold_set - detected_set)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1        = (2 * precision * recall / (precision + recall)
                 if (precision + recall) > 0 else 0.0)
    accuracy  = tp / (tp + fp + fn) if (tp + fp + fn) > 0 else 0.0

    # Per-type breakdown
    all_types = {_normalise_type(s["type"]) for s in detected + gold}
    by_type: dict[str, dict[str, Any]] = {}
    for pii_type in sorted(all_types):
        det_t = {k for k in detected_set if k[1] == pii_type}
        gld_t = {k for k in gold_set if k[1] == pii_type}
        tp_t = len(det_t & gld_t)
        fp_t = len(det_t - gld_t)
        fn_t = len(gld_t - det_t)
        p_t  = tp_t / (tp_t + fp_t) if (tp_t + fp_t) > 0 else 0.0
        r_t  = tp_t / (tp_t + fn_t) if (tp_t + fn_t) > 0 else 0.0
        f1_t = (2 * p_t * r_t / (p_t + r_t) if (p_t + r_t) > 0 else 0.0)
        by_type[pii_type] = {
            "tp": tp_t, "fp": fp_t, "fn": fn_t,
            "precision": round(p_t, 4),
            "recall": round(r_t, 4),
            "f1": round(f1_t, 4),
        }

    return PIIMetrics(
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1_score=round(f1, 4),
        accuracy=round(accuracy, 4),
        by_type=by_type,
    )


def save_metrics(metrics: PIIMetrics, path: str | Path) -> None:
    """Serialise *metrics* to a JSON file.

    Args:
        metrics: The computed :class:`PIIMetrics`.
        path:    Destination file path.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(asdict(metrics), fh, indent=2)


def _normalise_type(pii_type: str) -> str:
    """Map Presidio / spaCy / regex type labels to a canonical name.

    Args:
        pii_type: Raw label from any detector.

    Returns:
        Canonical label string.
    """
    mapping = {
        "EMAIL_ADDRESS":  "EMAIL",
        "PHONE_NUMBER":   "PHONE",
        "US_SSN":         "SSN",
        "ORGANIZATION":   "ORG",
        "LOCATION":       "LOC",
        "IN_AADHAAR":     "AADHAAR",
        "IN_PAN":         "PAN",
        "US_PASSPORT":    "PASSPORT",
        "IP_ADDRESS":     "IP",
        "IPv4":           "IP",
        "IPv6":           "IP",
        "DATE_TIME":      "DOB",
        "CREDIT_CARD":    "CREDIT_CARD",
    }
    return mapping.get(pii_type, pii_type)
