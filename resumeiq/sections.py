"""Resume structural section detection and ATS impact signal analysis."""

from __future__ import annotations

import re

from resumeiq.schemas import SectionAnalysisResult, SectionStatus

SECTION_HEADINGS: dict[str, tuple[str, ...]] = {
    "Summary / Objective": (
        "summary",
        "professional summary",
        "career summary",
        "objective",
        "career objective",
        "profile",
        "about me",
    ),
    "Skills": (
        "skills",
        "technical skills",
        "core competencies",
        "technologies",
        "tech stack",
        "skills & tools",
    ),
    "Experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "internship",
        "internships",
    ),
    "Projects": (
        "projects",
        "academic projects",
        "personal projects",
        "key projects",
        "selected projects",
    ),
    "Education": (
        "education",
        "academic background",
        "qualifications",
        "academic qualifications",
    ),
    "Certifications": (
        "certifications",
        "certificates",
        "licenses & certifications",
        "achievements",
        "awards",
    ),
}

ACTION_VERBS = {
    "accelerated",
    "achieved",
    "architected",
    "automated",
    "built",
    "collaborated",
    "configured",
    "created",
    "delivered",
    "deployed",
    "designed",
    "developed",
    "engineered",
    "enhanced",
    "evaluated",
    "executed",
    "implemented",
    "improved",
    "increased",
    "integrated",
    "launched",
    "led",
    "maintained",
    "migrated",
    "modeled",
    "optimized",
    "orchestrated",
    "reduced",
    "refactored",
    "resolved",
    "scaled",
    "streamlined",
    "tested",
    "trained",
}

_EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_PATTERN = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4}")
_LINK_PATTERN = re.compile(r"(?:https?://|github\.com/|linkedin\.com/)", re.IGNORECASE)
_METRIC_PATTERN = re.compile(
    r"(?:\b\d+(?:\.\d+)?%|\$\d[\d,]*(?:\.\d+)?[kKmMbB]?|\b\d+(?:\.\d+)?x\b|\b\d{2,}\+)",
    re.IGNORECASE,
)


def _is_heading_line(line: str, aliases: tuple[str, ...]) -> bool:
    """Check whether a normalized resume line looks like one of the section headings."""
    cleaned = re.sub(r"[:|\-–—•*#]+", " ", line).strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if cleaned in aliases:
        return True
    # Also allow short heading lines such as "technical skills & certifications".
    if len(cleaned.split()) <= 5:
        return any(re.search(rf"\b{re.escape(alias)}\b", cleaned) for alias in aliases)
    return False


def analyze_sections(resume_text: str) -> SectionAnalysisResult:
    """Inspect resume sections, contact indicators, action verbs, and quantified impact."""
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    words = re.findall(r"\b[A-Za-z0-9+#.-]+\b", resume_text)
    word_count = len(words)

    detected_sections: list[str] = []
    missing_sections: list[str] = []
    sections: list[SectionStatus] = []

    for section_name, aliases in SECTION_HEADINGS.items():
        found = any(_is_heading_line(line, aliases) for line in lines)
        sections.append(SectionStatus(name=section_name, detected=found))
        if found:
            detected_sections.append(section_name)
        else:
            missing_sections.append(section_name)

    has_email = bool(_EMAIL_PATTERN.search(resume_text))
    has_phone = bool(_PHONE_PATTERN.search(resume_text))
    has_links = bool(_LINK_PATTERN.search(resume_text))

    lower_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]+\b", resume_text)]
    action_verb_count = sum(1 for w in lower_words if w in ACTION_VERBS)
    quantified_metrics_count = len(_METRIC_PATTERN.findall(resume_text))

    # Completeness score (0-100): 75% section headings + 25% contact/links signals.
    # For fresher/student resumes, having either Experience or Projects satisfies practical work.
    core_checks = [
        "Skills" in detected_sections,
        "Education" in detected_sections,
        ("Experience" in detected_sections or "Projects" in detected_sections),
        "Summary / Objective" in detected_sections,
        "Certifications" in detected_sections,
    ]
    section_ratio = sum(core_checks) / len(core_checks)
    contact_ratio = (int(has_email) + int(has_phone) + int(has_links)) / 3.0
    completeness_score = round((section_ratio * 75.0) + (contact_ratio * 25.0), 1)

    # Impact score (0-100): action verbs (up to 40 pts), quantified metrics (up to 40 pts), length (20 pts).
    verb_pts = min(40.0, (action_verb_count / 8.0) * 40.0)
    metric_pts = min(40.0, (quantified_metrics_count / 4.0) * 40.0)
    if 180 <= word_count <= 950:
        length_pts = 20.0
    elif 90 <= word_count < 180 or 950 < word_count <= 1300:
        length_pts = 12.0
    else:
        length_pts = 5.0
    impact_score = round(min(100.0, verb_pts + metric_pts + length_pts), 1)

    return SectionAnalysisResult(
        detected_sections=detected_sections,
        missing_sections=missing_sections,
        sections=sections,
        word_count=word_count,
        action_verb_count=action_verb_count,
        quantified_metrics_count=quantified_metrics_count,
        has_email=has_email,
        has_phone=has_phone,
        has_links=has_links,
        completeness_score=completeness_score,
        impact_score=impact_score,
    )
