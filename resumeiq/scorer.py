"""TF-IDF cosine similarity and transparent ATS-style scoring engine."""

from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from resumeiq.schemas import (
    ScoreBreakdown,
    SectionAnalysisResult,
    SkillExtractionResult,
)


def compute_tfidf_similarity(resume_text: str, job_description: str) -> tuple[float, float, list[str]]:
    """Compute TF-IDF cosine similarity and top overlapping terms between resume and JD."""
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.-]*\b",
    )

    try:
        tfidf_matrix = vectorizer.fit_transform([resume_text, job_description])
    except ValueError:
        return 0.0, 0.0, []

    raw_cosine = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
    raw_cosine = max(0.0, min(1.0, round(raw_cosine, 4)))

    # Scale cosine similarity to an intuitive 0-100 component score.
    # On real resumes vs JDs, cosine similarity >= 0.65 indicates strong lexical alignment.
    normalized_score = round(min(100.0, (raw_cosine / 0.65) * 100.0), 1)

    feature_names = vectorizer.get_feature_names_out()
    resume_vec = tfidf_matrix[0].toarray().ravel()
    jd_vec = tfidf_matrix[1].toarray().ravel()
    overlap_weights = resume_vec * jd_vec

    top_indices = np.argsort(overlap_weights)[::-1]
    top_terms = [
        str(feature_names[idx])
        for idx in top_indices
        if overlap_weights[idx] > 0
    ][:10]

    return raw_cosine, normalized_score, top_terms


def _compatibility_label(overall_score: float) -> str:
    if overall_score >= 80.0:
        return "Strong Match"
    if overall_score >= 60.0:
        return "Good Match"
    if overall_score >= 40.0:
        return "Moderate Match"
    return "Needs Improvement"


def compute_score_breakdown(
    resume_text: str,
    job_description: str,
    skills: SkillExtractionResult,
    sections: SectionAnalysisResult,
) -> ScoreBreakdown:
    """Combine skill match, TF-IDF similarity, section completeness, and impact into ATS score."""
    raw_cosine, tfidf_score, top_terms = compute_tfidf_similarity(resume_text, job_description)

    if skills.jd_skills:
        overall = (
            0.40 * skills.match_percentage
            + 0.30 * tfidf_score
            + 0.15 * sections.completeness_score
            + 0.15 * sections.impact_score
        )
    else:
        # Fallback when JD contains no explicit catalog skills.
        overall = (
            0.60 * tfidf_score
            + 0.20 * sections.completeness_score
            + 0.20 * sections.impact_score
        )

    overall_rounded = round(max(0.0, min(100.0, overall)), 1)

    return ScoreBreakdown(
        overall_score=overall_rounded,
        compatibility_label=_compatibility_label(overall_rounded),
        skill_match_score=skills.match_percentage,
        tfidf_similarity_score=tfidf_score,
        raw_cosine_similarity=raw_cosine,
        section_completeness_score=sections.completeness_score,
        impact_score=sections.impact_score,
        top_matching_terms=top_terms,
    )


def generate_recommendations(
    scores: ScoreBreakdown,
    skills: SkillExtractionResult,
    sections: SectionAnalysisResult,
) -> list[str]:
    """Generate actionable, resume-specific ATS improvement recommendations."""
    tips: list[str] = []

    if skills.missing_skills:
        top_missing = ", ".join(skills.missing_skills[:6])
        tips.append(
            f"Add or highlight missing target skills if you have hands-on experience with them: {top_missing}."
        )

    if scores.tfidf_similarity_score < 55.0:
        tips.append(
            "Mirror key phrasing and domain terminology from the job description inside your project and experience bullet points."
        )

    if "Summary / Objective" in sections.missing_sections:
        tips.append(
            "Include a concise 2–3 line Professional Summary tailored to the target role at the top of your resume."
        )

    if "Experience" in sections.missing_sections and "Projects" in sections.missing_sections:
        tips.append(
            "Add an Experience or Projects section detailing technical deliverables, architecture choices, and outcomes."
        )

    if "Skills" in sections.missing_sections:
        tips.append(
            "Create a dedicated Technical Skills section grouped by category (Languages, Frameworks, Tools) for ATS parsing."
        )

    if sections.quantified_metrics_count < 2:
        tips.append(
            "Quantify your impact using numbers, percentages, latency reductions, or dataset sizes (e.g., 'Improved accuracy by 18%')."
        )

    if sections.action_verb_count < 5:
        tips.append(
            "Start bullet points with strong action verbs such as Developed, Architected, Automated, Optimized, or Deployed."
        )

    if not (sections.has_email and sections.has_links):
        tips.append(
            "Ensure your header contains a professional email address along with GitHub or LinkedIn profile links."
        )

    if sections.word_count < 180:
        tips.append(
            "Your resume appears brief; expand project descriptions with tech stack details and measurable results."
        )
    elif sections.word_count > 950:
        tips.append(
            "Consider trimming older or less relevant details to keep the resume crisp and scannable (1–2 pages)."
        )

    if not tips:
        tips.append(
            "Strong alignment overall. Tailor your top bullet points to emphasize the role's highest-priority requirements."
        )

    return tips
