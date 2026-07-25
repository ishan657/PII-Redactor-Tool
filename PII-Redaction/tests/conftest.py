"""
tests/conftest.py - Shared pytest fixtures for PII Redaction Tool tests.
"""

from __future__ import annotations

import sys
import os

# Ensure the project root is on the path for all test modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from pathlib import Path
from docx import Document

from mapping import PIIMapping
from fake_generator import FakeGenerator
from redactor import Redactor
from document_processor import DocumentProcessor


@pytest.fixture
def mapping() -> PIIMapping:
    """Return a fresh PIIMapping instance."""
    return PIIMapping()


@pytest.fixture
def generator(mapping: PIIMapping) -> FakeGenerator:
    """Return a seeded FakeGenerator backed by the shared mapping."""
    return FakeGenerator(mapping, seed=42)


@pytest.fixture
def redactor(mapping: PIIMapping, generator: FakeGenerator) -> Redactor:
    """Return a Redactor backed by the shared mapping and generator."""
    return Redactor(mapping, generator)


@pytest.fixture
def processor(redactor: Redactor) -> DocumentProcessor:
    """Return a DocumentProcessor backed by the shared redactor."""
    return DocumentProcessor(redactor)


@pytest.fixture
def simple_docx(tmp_path: Path) -> Path:
    """Create a simple one-paragraph DOCX and return its path."""
    doc = Document()
    doc.add_paragraph("John Smith can be reached at john@example.com or (555) 123-4567.")
    path = tmp_path / "simple.docx"
    doc.save(str(path))
    return path


@pytest.fixture
def pii_rich_docx(tmp_path: Path) -> Path:
    """Create a DOCX with multiple PII types and return its path."""
    doc = Document()
    doc.add_paragraph("Employee: Jane Doe")
    doc.add_paragraph("SSN: 523-88-4710")
    doc.add_paragraph("Email: jane.doe@corp.com")
    doc.add_paragraph("Phone: (312) 555-0194")
    doc.add_paragraph("IP: 192.168.1.50")
    doc.add_paragraph("Credit Card: 4532015112830366")

    table = doc.add_table(rows=2, cols=3)
    table.cell(0, 0).text = "Name"
    table.cell(0, 1).text = "Email"
    table.cell(0, 2).text = "Phone"
    table.cell(1, 0).text = "Jane Doe"
    table.cell(1, 1).text = "jane.doe@corp.com"
    table.cell(1, 2).text = "(312) 555-0194"

    path = tmp_path / "pii_rich.docx"
    doc.save(str(path))
    return path
