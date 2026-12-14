"""Pydantic schemas defining ResumeIQ inputs and structured analysis outputs."""

from pydantic import BaseModel, Field


class TextAnalysisRequest(BaseModel):
    """Request payload for analyzing raw resume text against a job description."""

    resume_text: str = Field(
        ...,
        min_length=30,
        max_length=100_000,
        description="Plain text extracted from a candidate resume.",
    )
    job_description: str = Field(
        ...,
        min_length=20,
        max_length=50_000,
        description="Target job description text.",
    )


class SkillCategoryMatch(BaseModel):
    """Skill match summary for a single taxonomy category."""

    category: str
    matched: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class SkillExtractionResult(BaseModel):
    """Extracted skills and gap analysis between resume and job description."""

    resume_skills: list[str] = Field(default_factory=list)
    jd_skills: list[str] = Field(default_factory=list)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    additional_skills: list[str] = Field(default_factory=list)
    match_percentage: float = Field(..., ge=0.0, le=100.0)
    by_category: list[SkillCategoryMatch] = Field(default_factory=list)


class SectionStatus(BaseModel):
    """Detection status for an individual resume section."""

    name: str
    detected: bool


class SectionAnalysisResult(BaseModel):
    """Structural and impact quality signals detected in the resume."""

    detected_sections: list[str] = Field(default_factory=list)
    missing_sections: list[str] = Field(default_factory=list)
    sections: list[SectionStatus] = Field(default_factory=list)
    word_count: int = Field(..., ge=0)
    action_verb_count: int = Field(..., ge=0)
    quantified_metrics_count: int = Field(..., ge=0)
    has_email: bool
    has_phone: bool
    has_links: bool
    completeness_score: float = Field(..., ge=0.0, le=100.0)
    impact_score: float = Field(..., ge=0.0, le=100.0)


class ScoreBreakdown(BaseModel):
    """Transparent ATS-style weighted score breakdown."""

    overall_score: float = Field(..., ge=0.0, le=100.0)
    compatibility_label: str
    skill_match_score: float = Field(..., ge=0.0, le=100.0)
    tfidf_similarity_score: float = Field(..., ge=0.0, le=100.0)
    raw_cosine_similarity: float = Field(..., ge=0.0, le=1.0)
    section_completeness_score: float = Field(..., ge=0.0, le=100.0)
    impact_score: float = Field(..., ge=0.0, le=100.0)
    top_matching_terms: list[str] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    """Complete structured output returned by ResumeIQ analysis."""

    filename: str | None = None
    extracted_char_count: int = Field(..., ge=0)
    extracted_word_count: int = Field(..., ge=0)
    scores: ScoreBreakdown
    skills: SkillExtractionResult
    sections: SectionAnalysisResult
    recommendations: list[str] = Field(default_factory=list)
