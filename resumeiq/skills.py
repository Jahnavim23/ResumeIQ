"""Domain skill taxonomy, normalization, and gap analysis."""

from __future__ import annotations

import re

from resumeiq.schemas import SkillCategoryMatch, SkillExtractionResult

# Canonical skill -> search aliases (case-insensitive).
SKILL_CATALOG: dict[str, dict[str, tuple[str, ...]]] = {
    "Programming Languages": {
        "Python": ("python", "python3"),
        "Java": ("java", "core java", "java 8", "java 17", "java 21"),
        "JavaScript": ("javascript", "js", "es6"),
        "TypeScript": ("typescript", "ts"),
        "C++": ("c++", "cpp"),
        "C#": ("c#", "csharp"),
        "C": ("c programming", "c language", "c/c++", "embedded c"),
        "Go": ("golang", "go programming"),
        "Rust": ("rust",),
        "SQL": ("sql", "t-sql", "pl/sql"),
        "R": ("r programming", "r language"),
        "Kotlin": ("kotlin",),
        "Bash": ("bash", "shell scripting", "shell script"),
    },
    "Backend & APIs": {
        "FastAPI": ("fastapi", "fast api"),
        "Flask": ("flask",),
        "Django": ("django", "django rest framework", "drf"),
        "Spring Boot": ("spring boot", "springboot", "spring framework"),
        "Node.js": ("node.js", "nodejs"),
        "Express.js": ("express.js", "expressjs", "express"),
        "REST API": ("rest api", "restful api", "restful services", "rest apis"),
        "GraphQL": ("graphql",),
        "Microservices": ("microservices", "microservice architecture"),
        "Swagger / OpenAPI": ("swagger", "openapi"),
    },
    "Frontend & UI": {
        "React": ("react", "react.js", "reactjs"),
        "Angular": ("angular", "angularjs"),
        "Vue.js": ("vue", "vue.js", "vuejs"),
        "Next.js": ("next.js", "nextjs"),
        "HTML5": ("html", "html5"),
        "CSS3": ("css", "css3"),
        "Tailwind CSS": ("tailwind", "tailwind css", "tailwindcss"),
        "Bootstrap": ("bootstrap",),
        "Streamlit": ("streamlit",),
    },
    "Data Science & AI/ML": {
        "Scikit-learn": ("scikit-learn", "sklearn"),
        "Pandas": ("pandas",),
        "NumPy": ("numpy",),
        "TensorFlow": ("tensorflow",),
        "PyTorch": ("pytorch",),
        "NLP": ("nlp", "natural language processing"),
        "TF-IDF": ("tf-idf", "tfidf"),
        "Machine Learning": ("machine learning", "ml"),
        "Deep Learning": ("deep learning",),
        "Computer Vision": ("computer vision", "opencv"),
        "Data Analysis": ("data analysis", "exploratory data analysis", "eda"),
        "Power BI": ("power bi", "powerbi"),
        "Tableau": ("tableau",),
    },
    "Databases & Storage": {
        "PostgreSQL": ("postgresql", "postgres"),
        "MySQL": ("mysql",),
        "MongoDB": ("mongodb", "mongo"),
        "SQLite": ("sqlite",),
        "Redis": ("redis",),
        "Elasticsearch": ("elasticsearch",),
    },
    "Cloud & DevOps": {
        "Docker": ("docker", "containerization"),
        "Kubernetes": ("kubernetes", "k8s"),
        "AWS": ("aws", "amazon web services"),
        "Azure": ("azure", "microsoft azure"),
        "Google Cloud": ("gcp", "google cloud", "google cloud platform"),
        "Git": ("git", "github", "gitlab"),
        "GitHub Actions": ("github actions",),
        "CI/CD": ("ci/cd", "ci cd", "continuous integration", "continuous deployment"),
        "Linux": ("linux", "ubuntu"),
        "Terraform": ("terraform",),
    },
    "Testing & Engineering": {
        "Pytest": ("pytest",),
        "Unit Testing": ("unit testing", "unit tests", "junit"),
        "Agile": ("agile", "scrum"),
        "OOP": ("oop", "object-oriented programming", "object oriented programming"),
        "Data Structures & Algorithms": ("data structures", "algorithms", "dsa"),
        "System Design": ("system design",),
    },
}


def _build_skill_pattern(aliases: tuple[str, ...]) -> re.Pattern[str]:
    """Compile a boundary-aware case-insensitive regex for a skill's aliases."""
    escaped = [re.escape(alias) for alias in sorted(aliases, key=len, reverse=True)]
    joined = "|".join(escaped)
    return re.compile(
        rf"(?<![A-Za-z0-9_/-])(?:{joined})(?![A-Za-z0-9+#_/-])",
        re.IGNORECASE,
    )


_COMPILED_PATTERNS: dict[str, dict[str, re.Pattern[str]]] = {
    category: {
        canonical: _build_skill_pattern(aliases)
        for canonical, aliases in skills.items()
    }
    for category, skills in SKILL_CATALOG.items()
}

# Extra guard for standalone 'C' inside comma-separated skill lists (e.g., "C, C++, Python").
_STANDALONE_C_LIST_PATTERN = re.compile(r"(?:[:,/|]\s*)C(?=\s*[,/|])")


def get_skill_taxonomy() -> dict[str, list[str]]:
    """Return all supported skill categories and canonical skill names."""
    return {category: list(skills.keys()) for category, skills in SKILL_CATALOG.items()}


def extract_skills_by_category(text: str) -> dict[str, list[str]]:
    """Extract canonical skills grouped by taxonomy category from free text."""
    found: dict[str, list[str]] = {}
    for category, patterns in _COMPILED_PATTERNS.items():
        matched_in_cat: list[str] = []
        for canonical, pattern in patterns.items():
            if pattern.search(text) or (
                canonical == "C" and _STANDALONE_C_LIST_PATTERN.search(text)
            ):
                matched_in_cat.append(canonical)
        if matched_in_cat:
            found[category] = matched_in_cat
    return found


def compare_skills(resume_text: str, job_description: str) -> SkillExtractionResult:
    """Compare extracted resume skills against job description requirements."""
    resume_by_cat = extract_skills_by_category(resume_text)
    jd_by_cat = extract_skills_by_category(job_description)

    resume_skills = sorted({s for skills in resume_by_cat.values() for s in skills})
    jd_skills = sorted({s for skills in jd_by_cat.values() for s in skills})

    resume_set = set(resume_skills)
    jd_set = set(jd_skills)

    matched_skills = sorted(resume_set & jd_set)
    missing_skills = sorted(jd_set - resume_set)
    additional_skills = sorted(resume_set - jd_set)

    if jd_skills:
        match_percentage = round((len(matched_skills) / len(jd_skills)) * 100.0, 1)
    else:
        match_percentage = 0.0

    by_category: list[SkillCategoryMatch] = []
    for category in SKILL_CATALOG:
        cat_jd = set(jd_by_cat.get(category, []))
        cat_resume = set(resume_by_cat.get(category, []))
        if cat_jd or cat_resume:
            by_category.append(
                SkillCategoryMatch(
                    category=category,
                    matched=sorted(cat_jd & cat_resume),
                    missing=sorted(cat_jd - cat_resume),
                )
            )

    return SkillExtractionResult(
        resume_skills=resume_skills,
        jd_skills=jd_skills,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        additional_skills=additional_skills,
        match_percentage=match_percentage,
        by_category=by_category,
    )
