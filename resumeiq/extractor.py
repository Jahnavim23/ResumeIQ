"""In-memory PDF and DOCX text extraction with strict validation."""

from __future__ import annotations

import io
import os
import re

from docx import Document
from pypdf import PdfReader

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB upload limit


class DocumentExtractionError(ValueError):
    """Raised when an uploaded resume fails validation or text extraction."""

    def __init__(self, message: str, error_code: str = "invalid_document", status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


def _normalize_text(raw_text: str) -> str:
    """Normalize line breaks and excessive whitespace while preserving structure."""
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw_text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()


def _extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from an in-memory PDF byte payload."""
    if not file_bytes.lstrip().startswith(b"%PDF"):
        raise DocumentExtractionError(
            "Invalid PDF file header. Please upload a valid PDF document.",
            error_code="corrupted_file",
            status_code=400,
        )

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        pages_text: list[str] = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages_text.append(page_text)
    except Exception as exc:  # pragma: no cover - defensive guard for malformed PDFs
        raise DocumentExtractionError(
            f"Unable to parse PDF content: {exc}",
            error_code="corrupted_file",
            status_code=400,
        ) from exc

    return _normalize_text("\n".join(pages_text))


def _extract_docx_text(file_bytes: bytes) -> str:
    """Extract text from paragraphs and tables in an in-memory DOCX payload."""
    if not file_bytes.startswith(b"PK"):
        raise DocumentExtractionError(
            "Invalid DOCX file signature. Please upload a valid Word (.docx) document.",
            error_code="corrupted_file",
            status_code=400,
        )

    try:
        doc = Document(io.BytesIO(file_bytes))
        chunks: list[str] = []

        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                chunks.append(paragraph.text)

        for table in doc.tables:
            for row in table.rows:
                row_values = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_values:
                    # Deduplicate merged adjacent cells while preserving order.
                    unique_cells = list(dict.fromkeys(row_values))
                    chunks.append(" | ".join(unique_cells))
    except Exception as exc:
        raise DocumentExtractionError(
            f"Unable to parse DOCX content: {exc}",
            error_code="corrupted_file",
            status_code=400,
        ) from exc

    return _normalize_text("\n".join(chunks))


def extract_text_from_bytes(file_bytes: bytes, filename: str) -> str:
    """Validate and extract plain text from an uploaded PDF or DOCX byte buffer."""
    if not filename or not filename.strip():
        raise DocumentExtractionError(
            "A valid filename is required.",
            error_code="invalid_filename",
            status_code=400,
        )

    ext = os.path.splitext(filename.strip())[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentExtractionError(
            f"Unsupported file format '{ext or 'unknown'}'. Only .pdf and .docx files are accepted.",
            error_code="unsupported_format",
            status_code=415,
        )

    if not file_bytes:
        raise DocumentExtractionError(
            "Uploaded file is empty.",
            error_code="empty_file",
            status_code=400,
        )

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise DocumentExtractionError(
            f"File exceeds the {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB limit.",
            error_code="file_too_large",
            status_code=413,
        )

    extracted = _extract_pdf_text(file_bytes) if ext == ".pdf" else _extract_docx_text(file_bytes)

    if len(extracted) < 20:
        raise DocumentExtractionError(
            "Could not extract readable text from the document. Scanned image-only PDFs are not supported.",
            error_code="empty_text",
            status_code=422,
        )

    return extracted
