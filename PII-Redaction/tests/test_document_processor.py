"""
tests/test_document_processor.py - Unit tests for DocumentProcessor.

Uses python-docx to create in-memory documents and verifies that
formatting is preserved and PII is replaced.
"""

from __future__ import annotations

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import io
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from docx import Document
from docx.shared import Pt

from mapping import PIIMapping
from fake_generator import FakeGenerator
from redactor import Redactor
from document_processor import DocumentProcessor


def _make_processor() -> DocumentProcessor:
    mapping   = PIIMapping()
    generator = FakeGenerator(mapping, seed=7)
    redactor  = Redactor(mapping, generator)
    return DocumentProcessor(redactor)


def _doc_with_paragraph(text: str) -> Document:
    doc = Document()
    doc.add_paragraph(text)
    return doc


class TestDocumentProcessor:

    @patch("redactor.detect_all")
    def test_clean_document_unchanged(self, mock_detect, tmp_path):
        mock_detect.return_value = []
        doc = _doc_with_paragraph("No PII here at all.")
        src = tmp_path / "in.docx"
        dst = tmp_path / "out.docx"
        doc.save(str(src))

        processor = _make_processor()
        stats = processor.process(src, dst)

        result = Document(str(dst))
        texts = [p.text for p in result.paragraphs if p.text.strip()]
        assert "No PII here at all." in texts

    @patch("redactor.detect_all")
    def test_pii_replaced_in_paragraph(self, mock_detect, tmp_path):
        mock_detect.return_value = [
            {"start": 0, "end": 10, "text": "John Smith", "type": "PERSON", "score": 0.9},
        ]
        doc = _doc_with_paragraph("John Smith is an employee.")
        src = tmp_path / "in.docx"
        dst = tmp_path / "out.docx"
        doc.save(str(src))

        processor = _make_processor()
        processor.process(src, dst)

        result = Document(str(dst))
        body_text = " ".join(p.text for p in result.paragraphs)
        assert "John Smith" not in body_text

    @patch("redactor.detect_all")
    def test_stats_returned(self, mock_detect, tmp_path):
        mock_detect.return_value = []
        doc = _doc_with_paragraph("Hello world.")
        src = tmp_path / "in.docx"
        dst = tmp_path / "out.docx"
        doc.save(str(src))

        processor = _make_processor()
        stats = processor.process(src, dst)

        assert "paragraphs_processed" in stats
        assert "total_detected" in stats
        assert "total_replaced" in stats

    @patch("redactor.detect_all")
    def test_table_cell_processed(self, mock_detect, tmp_path):
        mock_detect.return_value = [
            {"start": 0, "end": 5, "text": "Alice", "type": "PERSON", "score": 0.85},
        ]
        doc = Document()
        table = doc.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Alice"
        table.cell(0, 1).text = "Engineer"
        src = tmp_path / "in.docx"
        dst = tmp_path / "out.docx"
        doc.save(str(src))

        processor = _make_processor()
        stats = processor.process(src, dst)
        assert stats["cells_processed"] >= 2

    def test_missing_input_raises(self, tmp_path):
        processor = _make_processor()
        with pytest.raises(Exception):
            processor.process(tmp_path / "nonexistent.docx", tmp_path / "out.docx")

    @patch("redactor.detect_all")
    def test_output_created(self, mock_detect, tmp_path):
        mock_detect.return_value = []
        doc = _doc_with_paragraph("Simple text.")
        src = tmp_path / "in.docx"
        dst = tmp_path / "out.docx"
        doc.save(str(src))

        processor = _make_processor()
        processor.process(src, dst)
        assert dst.exists()

    @patch("redactor.detect_all")
    def test_bold_run_preserved(self, mock_detect, tmp_path):
        """Bold formatting on a run should survive redaction."""
        mock_detect.return_value = []
        doc = Document()
        para = doc.add_paragraph()
        run = para.add_run("Bold text")
        run.bold = True
        src = tmp_path / "in.docx"
        dst = tmp_path / "out.docx"
        doc.save(str(src))

        processor = _make_processor()
        processor.process(src, dst)

        result = Document(str(dst))
        for para in result.paragraphs:
            for run in para.runs:
                if run.text == "Bold text":
                    assert run.bold is True
