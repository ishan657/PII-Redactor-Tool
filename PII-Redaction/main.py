#!/usr/bin/env python3
"""
main.py - CLI entry point for the PII Redaction Tool.

Usage:
    python main.py input.docx output.docx [--evaluate] [--seed SEED]

Options:
    --evaluate      Run the evaluation pipeline and generate reports.
    --seed SEED     Integer seed for deterministic fake generation (default: 42).
    --metrics PATH  Path for evaluation_metrics.json  (default: evaluation_metrics.json)
    --strategy PATH Path for Evaluation_Strategy.pdf  (default: docs/Evaluation_Strategy.pdf)

Example:
    python main.py tests/sample_input.docx output_redacted.docx
    python main.py tests/sample_input.docx tests/sample_output.docx --evaluate
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from logger import get_logger
from mapping import PIIMapping
from fake_generator import FakeGenerator
from redactor import Redactor
from document_processor import DocumentProcessor

log = get_logger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Argument list (``sys.argv[1:]`` if ``None``).

    Returns:
        Parsed :class:`argparse.Namespace`.
    """
    parser = argparse.ArgumentParser(
        prog="pii-redact",
        description="Detect and replace PII in DOCX documents.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("input",  help="Path to the source DOCX file.")
    parser.add_argument("output", help="Path for the redacted DOCX file.")
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Run evaluation pipeline and generate PDFs.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="RNG seed for deterministic fake generation (default: 42).",
    )
    parser.add_argument(
        "--metrics",
        default="evaluation_metrics.json",
        help="Path for evaluation_metrics.json.",
    )
    parser.add_argument(
        "--strategy",
        default="docs/Evaluation_Strategy.pdf",
        help="Path for Evaluation_Strategy.pdf.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the PII redaction pipeline.

    Args:
        argv: Optional argument list (defaults to sys.argv).

    Returns:
        Exit code: 0 on success, 1 on error.
    """
    args = parse_args(argv)

    input_path = Path(args.input)
    output_path = Path(args.output)

    # --- Validation ---
    if not input_path.exists():
        log.error("Input file not found: %s", input_path)
        print(f"[ERROR] Input file not found: {input_path}", file=sys.stderr)
        return 1

    if input_path.suffix.lower() != ".docx":
        log.error("Input file must be a .docx file: %s", input_path)
        print("[ERROR] Only .docx files are supported.", file=sys.stderr)
        return 1

    if args.evaluate:
        # Full evaluation pipeline
        from evaluation import run_evaluation
        log.info("Running evaluation pipeline …")
        print("\n" + "=" * 60)
        print("  PII Redaction Tool – Evaluation Mode")
        print("=" * 60)
        try:
            metrics = run_evaluation(
                input_docx=input_path,
                output_docx=output_path,
                metrics_json=Path(args.metrics),
                strategy_pdf=Path(args.strategy),
            )
        except Exception as exc:
            log.exception("Evaluation failed: %s", exc)
            print(f"[ERROR] Evaluation failed: {exc}", file=sys.stderr)
            return 1

        _print_evaluation_report(metrics, args)
        return 0

    # --- Standard redaction ---
    print("\n" + "=" * 60)
    print("  PII Redaction Tool")
    print("=" * 60)
    print(f"  Input  : {input_path}")
    print(f"  Output : {output_path}")
    print("-" * 60)

    t0 = time.perf_counter()

    mapping = PIIMapping()
    generator = FakeGenerator(mapping, seed=args.seed)
    redactor = Redactor(mapping, generator)
    processor = DocumentProcessor(redactor)

    try:
        stats = processor.process(input_path, output_path)
    except Exception as exc:
        log.exception("Redaction failed: %s", exc)
        print(f"[ERROR] Redaction failed: {exc}", file=sys.stderr)
        return 1

    elapsed = time.perf_counter() - t0

    print(f"  PII detected   : {stats['total_detected']}")
    print(f"  PII replaced   : {stats['total_replaced']}")
    print(f"  Paragraphs     : {stats['paragraphs_processed']}")
    print(f"  Table cells    : {stats['cells_processed']}")
    print(f"  Processing time: {elapsed:.2f} s")
    print("-" * 60)
    print(f"  ✓ Redacted document saved → {output_path}")
    print("=" * 60 + "\n")

    return 0


def _print_evaluation_report(  # type: ignore[name-defined]
    metrics: "PIIMetrics", args: argparse.Namespace
) -> None:
    """Print a formatted evaluation summary to stdout.

    Args:
        metrics: Computed PIIMetrics.
        args:    Parsed CLI arguments.
    """
    print("\n" + "=" * 60)
    print("  Evaluation Results")
    print("=" * 60)
    print(f"  True Positives  : {metrics.true_positives}")
    print(f"  False Positives : {metrics.false_positives}")
    print(f"  False Negatives : {metrics.false_negatives}")
    print(f"  Precision       : {metrics.precision:.4f}")
    print(f"  Recall          : {metrics.recall:.4f}")
    print(f"  F1 Score        : {metrics.f1_score:.4f}")
    print(f"  Accuracy        : {metrics.accuracy:.4f}")
    print("-" * 60)
    print(f"  Metrics JSON    → {args.metrics}")
    print(f"  Strategy PDF    → {args.strategy}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    sys.exit(main())
