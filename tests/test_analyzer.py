"""End-to-end tests for ResumeIQ analysis orchestrator and privacy guarantees."""

from pathlib import Path

from resumeiq.analyzer import analyze_resume_file, analyze_resume_text
from tests.conftest import build_synthetic_pdf_bytes


def test_analyze_resume_file_does_not_persist_uploads(
    tmp_path: Path,
    strong_resume_text: str,
    backend_jd_text: str,
) -> None:
    lines = [line for line in strong_resume_text.splitlines() if line.strip()][:20]
    pdf_bytes = build_synthetic_pdf_bytes(lines)

    response = analyze_resume_file(
        file_bytes=pdf_bytes,
        filename="ephemeral_resume.pdf",
        job_description=backend_jd_text,
    )

    assert response.filename == "ephemeral_resume.pdf"
    assert response.extracted_word_count > 30
    assert response.scores.overall_score > 0
    # Verify no uploads directory was created in project root.
    assert not Path("uploads").exists()
    assert list(tmp_path.iterdir()) == []


def test_analyze_resume_text_sections_detection(
    strong_resume_text: str,
    backend_jd_text: str,
) -> None:
    result = analyze_resume_text(strong_resume_text, backend_jd_text)
    assert "Skills" in result.sections.detected_sections
    assert "Experience" in result.sections.detected_sections
    assert "Projects" in result.sections.detected_sections
    assert "Education" in result.sections.detected_sections
    assert result.sections.has_email is True
    assert result.sections.has_links is True
    assert result.sections.quantified_metrics_count >= 3
