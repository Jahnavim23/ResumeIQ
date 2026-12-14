"""High-level ResumeIQ analysis orchestrator."""

from __future__ import annotations

import re

from resumeiq.extractor import extract_text_from_bytes
from resumeiq.schemas import AnalysisResponse
from resumeiq.scorer import compute_score_breakdown, generate_recommendations
from resumeiq.sections import analyze_sections
from resumeiq.skills import compare_skills


def analyze_resume_text(
    resume_text: str,
    job_description: str,
    filename: str | None = None,
) -> AnalysisResponse:
    """Run full NLP skill extraction, section audit, and ATS compatibility scoring."""
    clean_resume = resume_text.strip()
    clean_jd = job_description.strip()

    if len(clean_resume) < 30:
        raise ValueError("Resume text must contain at least 30 characters.")
    if len(clean_jd) < 20:
        raise ValueError("Job description must contain at least 20 characters.")

    skills = compare_skills(clean_resume, clean_jd)
    sections = analyze_sections(clean_resume)
    scores = compute_score_breakdown(clean_resume, clean_jd, skills, sections)
    recommendations = generate_recommendations(scores, skills, sections)

    words = re.findall(r"\b[A-Za-z0-9+#.-]+\b", clean_resume)

    return AnalysisResponse(
        filename=filename,
        extracted_char_count=len(clean_resume),
        extracted_word_count=len(words),
        scores=scores,
        skills=skills,
        sections=sections,
        recommendations=recommendations,
    )


def analyze_resume_file(
    file_bytes: bytes,
    filename: str,
    job_description: str,
) -> AnalysisResponse:
    """Extract text in-memory from PDF/DOCX bytes and run full compatibility analysis."""
    extracted_text = extract_text_from_bytes(file_bytes, filename)
    return analyze_resume_text(
        resume_text=extracted_text,
        job_description=job_description,
        filename=filename,
    )
