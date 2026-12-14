"""Tests for in-memory PDF and DOCX resume extraction and validation."""

import pytest

from resumeiq.extractor import (
    MAX_FILE_SIZE_BYTES,
    DocumentExtractionError,
    extract_text_from_bytes,
)
from tests.conftest import build_synthetic_docx_bytes, build_synthetic_pdf_bytes


def test_extract_valid_synthetic_pdf(strong_resume_text: str) -> None:
    lines = [line for line in strong_resume_text.splitlines() if line.strip()][:12]
    pdf_bytes = build_synthetic_pdf_bytes(lines)

    extracted = extract_text_from_bytes(pdf_bytes, "synthetic_candidate.pdf")
    assert "Alex Rivera" in extracted
    assert "FastAPI" in extracted
    assert "Scikit-learn" in extracted


def test_extract_valid_synthetic_docx_including_tables() -> None:
    docx_bytes = build_synthetic_docx_bytes(
        lines=[
            "Taylor Demo",
            "PROFESSIONAL SUMMARY",
            "Software engineer experienced in Python and FastAPI.",
        ],
        table_rows=[("Technical Skills", "Python, Scikit-learn, PostgreSQL, Pytest")],
    )

    extracted = extract_text_from_bytes(docx_bytes, "synthetic_candidate.docx")
    assert "Taylor Demo" in extracted
    assert "PostgreSQL" in extracted
    assert "Pytest" in extracted


def test_reject_unsupported_extension() -> None:
    with pytest.raises(DocumentExtractionError) as exc_info:
        extract_text_from_bytes(b"plain text resume content", "resume.txt")
    assert exc_info.value.status_code == 415
    assert exc_info.value.error_code == "unsupported_format"


def test_reject_empty_file() -> None:
    with pytest.raises(DocumentExtractionError) as exc_info:
        extract_text_from_bytes(b"", "empty.pdf")
    assert exc_info.value.status_code == 400
    assert exc_info.value.error_code == "empty_file"


def test_reject_corrupted_pdf_header() -> None:
    with pytest.raises(DocumentExtractionError) as exc_info:
        extract_text_from_bytes(b"NOT_A_PDF_HEADER_CONTENT", "fake.pdf")
    assert exc_info.value.status_code == 400
    assert exc_info.value.error_code == "corrupted_file"


def test_reject_corrupted_docx_signature() -> None:
    with pytest.raises(DocumentExtractionError) as exc_info:
        extract_text_from_bytes(b"INVALID_DOCX_BYTES", "fake.docx")
    assert exc_info.value.status_code == 400
    assert exc_info.value.error_code == "corrupted_file"


def test_reject_oversized_file() -> None:
    oversized = b"%PDF-1.4\n" + (b"0" * MAX_FILE_SIZE_BYTES)
    with pytest.raises(DocumentExtractionError) as exc_info:
        extract_text_from_bytes(oversized, "huge.pdf")
    assert exc_info.value.status_code == 413
    assert exc_info.value.error_code == "file_too_large"
