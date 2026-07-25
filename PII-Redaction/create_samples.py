"""
create_samples.py - Generate sample_input.docx with realistic fake PII.

Run this script once to produce the sample files used in tests and demos:
    python create_samples.py

Outputs:
    tests/sample_input.docx  – Document with realistic PII in all formats.
    tests/sample_output.docx – Redacted version (produced by the full pipeline).
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# ---------------------------------------------------------------------------
# Realistic PII samples (all fictional)
# ---------------------------------------------------------------------------

FULL_TEXT = """
CONFIDENTIAL EMPLOYEE RECORDS
Human Resources Department — Internal Use Only

PERSONAL INFORMATION
Full Name:     John Michael Smith
Date of Birth: 03/15/1985
Social Security Number: 412-37-8920
Passport Number: A2847193
PAN Card: BKRPS3456Q
Aadhaar Number: 2345 6789 0123

CONTACT DETAILS
Email Address:     john.smith@techcorp.com
Personal Email:    jsmith1985@gmail.com
Phone Number:      (415) 555-8273
Work Phone:        +1-650-555-9102
Home Address:      742 Evergreen Terrace, Springfield, IL 62701
Office Address:    350 Fifth Avenue, Suite 4100, New York, NY 10118

FINANCIAL INFORMATION
Credit Card Number: 4532015112830366
Bank Account:       987654321
Routing Number:     021000021

EMPLOYER INFORMATION
Company Name:     TechCorp Solutions Inc.
Position:         Senior Software Engineer
Employee ID:      EMP-20394
Start Date:       January 15, 2018
Manager:          Sarah Elizabeth Johnson

SECOND EMPLOYEE
Full Name:        Emily Rose Davis
DOB:              07/22/1990
SSN:              523-88-4710
Email:            emily.davis@techcorp.com
Mobile:           (312) 555-0194
Address:          1600 Pennsylvania Avenue NW, Washington, DC 20500
Company:          Global Innovations LLC
Credit Card:      5425233430109903

NETWORK INFORMATION
Server IP (IPv4): 192.168.10.45
Backup Server:    10.0.0.254
IPv6 Address:     2001:0db8:85a3:0000:0000:8a2e:0370:7334
DNS Server:       8.8.8.8

INDIA-SPECIFIC PII
Aadhaar Number:   9876 5432 1098
PAN Number:       CPATS9123J
PIN Code:         400001
State:            Maharashtra

THIRD PERSON
Name:             Robert James Wilson
Email:            r.wilson@globalinno.com
Phone:            +44 20 7946 0958
SSN:              301-55-9872
DOB:              December 3, 1978
Passport:         B9283746
Company:          Global Innovations LLC
Credit Card:      3714 496353 98431
"""

TABLE_DATA = [
    ["Employee ID", "Name",               "Email",                      "Phone",          "SSN"],
    ["EMP-001",     "John Michael Smith",  "john.smith@techcorp.com",    "(415) 555-8273", "412-37-8920"],
    ["EMP-002",     "Emily Rose Davis",    "emily.davis@techcorp.com",   "(312) 555-0194", "523-88-4710"],
    ["EMP-003",     "Robert James Wilson", "r.wilson@globalinno.com",    "+44 20 7946 0958","301-55-9872"],
]

FOOTER_TEXT = (
    "CONFIDENTIAL | TechCorp Solutions Inc. | john.smith@techcorp.com | "
    "© 2024 All rights reserved | Contact: (415) 555-8273"
)

HEADER_TEXT = "Employee Records — John Michael Smith | john.smith@techcorp.com"


# ---------------------------------------------------------------------------
# Document builder
# ---------------------------------------------------------------------------

def build_sample_input(path: Path) -> None:
    """Write a richly formatted DOCX with PII to *path*.

    Args:
        path: Destination file path.
    """
    doc = Document()

    # ---- Header ----
    section = doc.sections[0]
    header = section.header
    header_para = header.paragraphs[0]
    header_para.text = HEADER_TEXT
    header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _style_para(header_para, bold=True, size=9)

    # ---- Footer ----
    footer = section.footer
    footer_para = footer.paragraphs[0]
    footer_para.text = FOOTER_TEXT
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _style_para(footer_para, size=8)

    # ---- Title ----
    title = doc.add_heading("Confidential Employee Records", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph("Human Resources Department — Internal Use Only")
    doc.add_paragraph("")

    # ---- Section 1: Personal Info ----
    doc.add_heading("Section 1: Personal Information", level=1)

    for line in FULL_TEXT.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        if line.isupper():
            doc.add_heading(line, level=2)
        else:
            doc.add_paragraph(line)

    # ---- Section 2: Employee Table ----
    doc.add_heading("Section 2: Employee Roster", level=1)
    doc.add_paragraph("The following table lists all employees with personal data on file:")

    table = doc.add_table(rows=len(TABLE_DATA), cols=len(TABLE_DATA[0]))
    table.style = "Table Grid"

    for row_idx, row_data in enumerate(TABLE_DATA):
        row = table.rows[row_idx]
        for col_idx, cell_text in enumerate(row_data):
            cell = row.cells[col_idx]
            cell.text = cell_text
            run = cell.paragraphs[0].runs[0] if cell.paragraphs[0].runs else None
            if row_idx == 0 and run:
                run.bold = True

    doc.add_paragraph("")

    # ---- Section 3: Bullet list ----
    doc.add_heading("Section 3: Access Privileges", level=1)
    bullets = [
        "john.smith@techcorp.com – Admin access to all systems",
        "emily.davis@techcorp.com – Read-only access",
        "r.wilson@globalinno.com – Write access to Project Alpha",
        "Server 192.168.10.45 – Production database host",
        "Server 2001:0db8:85a3:0000:0000:8a2e:0370:7334 – Backup node",
    ]
    for bullet in bullets:
        p = doc.add_paragraph(bullet, style="List Bullet")

    doc.add_paragraph("")

    # ---- Section 4: Nested table ----
    doc.add_heading("Section 4: Financial Summary", level=1)
    outer_table = doc.add_table(rows=2, cols=2)
    outer_table.style = "Table Grid"
    outer_table.cell(0, 0).text = "Card Holder"
    outer_table.cell(0, 1).text = "John Michael Smith"
    outer_table.cell(1, 0).text = "Credit Card"
    outer_table.cell(1, 1).text = "4532015112830366"

    doc.add_paragraph("")
    doc.add_paragraph(
        "All financial data is stored under AES-256 encryption. "
        "For questions contact emily.davis@techcorp.com or call (312) 555-0194."
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    print(f"[✓] sample_input.docx saved → {path}")


def _style_para(para, bold: bool = False, size: int = 11) -> None:
    """Apply font size and optionally bold to all runs in *para*.

    Args:
        para: python-docx Paragraph.
        bold: Whether to make runs bold.
        size: Font size in points.
    """
    for run in para.runs:
        run.bold = bold
        run.font.size = Pt(size)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Generate sample_input.docx and sample_output.docx."""
    tests_dir = Path("tests")
    input_path = tests_dir / "sample_input.docx"
    output_path = tests_dir / "sample_output.docx"

    print("Building sample_input.docx …")
    build_sample_input(input_path)

    print("Running redaction pipeline to produce sample_output.docx …")
    try:
        from mapping import PIIMapping
        from fake_generator import FakeGenerator
        from redactor import Redactor
        from document_processor import DocumentProcessor

        mapping   = PIIMapping()
        generator = FakeGenerator(mapping, seed=42)
        redactor  = Redactor(mapping, generator)
        processor = DocumentProcessor(redactor)
        stats = processor.process(input_path, output_path)

        print(f"[✓] sample_output.docx saved → {output_path}")
        print(f"    PII detected: {stats['total_detected']}")
        print(f"    PII replaced: {stats['total_replaced']}")

    except Exception as exc:
        print(f"[!] Redaction failed: {exc}")
        print("    sample_output.docx was not generated.")
        sys.exit(1)


if __name__ == "__main__":
    main()
