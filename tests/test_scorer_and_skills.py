"""Tests for skill extraction, normalization, TF-IDF similarity, and ATS scoring."""

from resumeiq.scorer import compute_score_breakdown, generate_recommendations
from resumeiq.sections import analyze_sections
from resumeiq.skills import compare_skills, extract_skills_by_category


def test_skill_alias_normalization_and_boundaries() -> None:
    sample_text = (
        "Built REST APIs using Fast API, sklearn, Postgres, and ReactJS. "
        "Strong JavaScript and C++ fundamentals."
    )
    extracted = extract_skills_by_category(sample_text)
    flat_skills = {skill for skills in extracted.values() for skill in skills}

    assert "FastAPI" in flat_skills
    assert "Scikit-learn" in flat_skills
    assert "PostgreSQL" in flat_skills
    assert "React" in flat_skills
    assert "JavaScript" in flat_skills
    assert "C++" in flat_skills
    # Ensure JavaScript does not falsely match Java, and C++ does not falsely match C.
    assert "Java" not in flat_skills
    assert "C" not in flat_skills


def test_skill_gap_identification() -> None:
    resume = "Skills: Python, FastAPI, SQL, Git, Pytest"
    jd = "Looking for Python, FastAPI, Docker, Kubernetes, PostgreSQL, Pytest"

    result = compare_skills(resume, jd)
    assert result.matched_skills == ["FastAPI", "Pytest", "Python"]
    assert result.missing_skills == ["Docker", "Kubernetes", "PostgreSQL"]
    assert "Git" in result.additional_skills
    assert result.match_percentage == 50.0


def test_strong_resume_outscores_weak_resume(
    strong_resume_text: str,
    weak_resume_text: str,
    backend_jd_text: str,
) -> None:
    strong_skills = compare_skills(strong_resume_text, backend_jd_text)
    strong_sections = analyze_sections(strong_resume_text)
    strong_scores = compute_score_breakdown(
        strong_resume_text, backend_jd_text, strong_skills, strong_sections
    )

    weak_skills = compare_skills(weak_resume_text, backend_jd_text)
    weak_sections = analyze_sections(weak_resume_text)
    weak_scores = compute_score_breakdown(
        weak_resume_text, backend_jd_text, weak_skills, weak_sections
    )

    assert strong_scores.overall_score > weak_scores.overall_score
    assert strong_scores.overall_score >= 70.0
    assert 0.0 <= strong_scores.raw_cosine_similarity <= 1.0
    assert len(strong_scores.top_matching_terms) > 0

    weak_tips = generate_recommendations(weak_scores, weak_skills, weak_sections)
    assert any("missing" in tip.lower() for tip in weak_tips)
    assert any("quantify" in tip.lower() for tip in weak_tips)
