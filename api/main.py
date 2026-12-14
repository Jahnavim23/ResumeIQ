"""FastAPI REST API with OpenAPI/Swagger documentation for ResumeIQ."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from resumeiq.analyzer import analyze_resume_file, analyze_resume_text
from resumeiq.extractor import DocumentExtractionError
from resumeiq.schemas import AnalysisResponse, TextAnalysisRequest
from resumeiq.skills import get_skill_taxonomy

APP_VERSION = "1.0.0"

app = FastAPI(
    title="ResumeIQ API",
    description=(
        "Intelligent Resume Analysis & Job Compatibility System powered by "
        "Python, FastAPI, and Scikit-learn TF-IDF + Cosine Similarity. "
        "Processes uploaded PDF/DOCX resumes strictly in-memory without persistent storage."
    ),
    version=APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.exception_handler(DocumentExtractionError)
async def document_extraction_exception_handler(_, exc: DocumentExtractionError) -> JSONResponse:
    """Return structured JSON errors for invalid or unreadable uploaded documents."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error_code": exc.error_code, "detail": exc.message},
    )


@app.get("/", tags=["Health"])
async def root() -> dict[str, str]:
    """Basic service metadata and interactive Swagger documentation path."""
    return {
        "service": "ResumeIQ – Intelligent Resume Analysis & Job Compatibility System",
        "version": APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Liveness check endpoint."""
    return {
        "status": "healthy",
        "version": APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/skills", tags=["Skills"])
async def list_supported_skills() -> dict[str, object]:
    """Return the categorized skill taxonomy used for resume and JD extraction."""
    taxonomy = get_skill_taxonomy()
    total_skills = sum(len(items) for items in taxonomy.values())
    return {
        "total_skills": total_skills,
        "categories": taxonomy,
    }


@app.post(
    "/api/v1/analyze-text",
    response_model=AnalysisResponse,
    tags=["Analysis"],
    summary="Analyze raw resume text against a job description",
)
async def analyze_text_endpoint(payload: TextAnalysisRequest) -> AnalysisResponse:
    """Analyze pre-extracted resume text and target job description using TF-IDF & skill matching."""
    try:
        return analyze_resume_text(
            resume_text=payload.resume_text,
            job_description=payload.job_description,
            filename=None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post(
    "/api/v1/analyze",
    response_model=AnalysisResponse,
    tags=["Analysis"],
    summary="Upload PDF/DOCX resume and analyze compatibility against a job description",
)
async def analyze_file_endpoint(
    file: UploadFile = File(..., description="Resume file in .pdf or .docx format (max 5 MB)."),
    job_description: str = Form(
        ...,
        min_length=20,
        max_length=50_000,
        description="Target job description text.",
    ),
) -> AnalysisResponse:
    """Parse an uploaded PDF/DOCX resume in-memory and return transparent ATS compatibility scores."""
    clean_jd = job_description.strip()
    if len(clean_jd) < 20:
        raise HTTPException(
            status_code=422,
            detail="Job description must contain at least 20 non-whitespace characters.",
        )

    file_bytes = await file.read()
    filename = file.filename or "resume"

    try:
        return analyze_resume_file(
            file_bytes=file_bytes,
            filename=filename,
            job_description=clean_jd,
        )
    except DocumentExtractionError:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
