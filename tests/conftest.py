"""Shared synthetic document builders and test fixtures (zero real PII)."""

from __future__ import annotations

import io
import pytest
from docx import Document

from resumeiq.samples import SAMPLE_JOB_DESCRIPTIONS, SYNTHETIC_RESUMES


def build_synthetic_pdf_bytes(text_lines: list[str]) -> bytes:
    """Create a minimal valid single-page PDF 1.4 in memory using standard Type1 Helvetica."""
    escaped_ops = ["BT", "/F1 11 Tf", "50 760 Td", "14 TL"]
    for idx, line in enumerate(text_lines):
        safe_line = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if idx == 0:
            escaped_ops.append(f"({safe_line}) Tj")
        else:
            escaped_ops.append(f"T* ({safe_line}) Tj")
    escaped_ops.append("ET")
    stream_bytes = "\n".join(escaped_ops).encode("latin-1", errors="replace")

    objects: list[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
    ]

    pdf_buffer = io.BytesIO()
    pdf_buffer.write(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objects:
        offsets.append(pdf_buffer.tell())
        pdf_buffer.write(obj)

    xref_offset = pdf_buffer.tell()
    pdf_buffer.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf_buffer.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf_buffer.write(f"{offset:010d} 00000 n \n".encode("ascii"))

    pdf_buffer.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return pdf_buffer.getvalue()


def build_synthetic_docx_bytes(lines: list[str], table_rows: list[tuple[str, str]] | None = None) -> bytes:
    """Create an in-memory DOCX resume document containing paragraphs and optional tables."""
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)

    if table_rows:
        table = doc.add_table(rows=len(table_rows), cols=2)
        for row_idx, (col_a, col_b) in enumerate(table_rows):
            table.cell(row_idx, 0).text = col_a
            table.cell(row_idx, 1).text = col_b

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture()
def strong_resume_text() -> str:
    return SYNTHETIC_RESUMES["Strong Python & ML Graduate (Synthetic)"]


@pytest.fixture()
def weak_resume_text() -> str:
    return SYNTHETIC_RESUMES["Early-Stage Fresher Resume (Needs Improvement)"]


@pytest.fixture()
def backend_jd_text() -> str:
    return SAMPLE_JOB_DESCRIPTIONS["Python Backend & AI Engineer (Entry-Level)"]
