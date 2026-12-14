"""FastAPI endpoint and OpenAPI/Swagger tests using synthetic payloads."""

from fastapi.testclient import TestClient

from api.main import app
from tests.conftest import build_synthetic_docx_bytes, build_synthetic_pdf_bytes

client = TestClient(app)


def test_health_and_docs_endpoints() -> None:
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert root_resp.json()["docs"] == "/docs"

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "healthy"

    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200

    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    assert openapi_resp.json()["info"]["title"] == "ResumeIQ API"


def test_skills_taxonomy_endpoint() -> None:
    resp = client.get("/api/v1/skills")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["total_skills"] >= 40
    assert "Programming Languages" in payload["categories"]


def test_analyze_text_endpoint(strong_resume_text: str, backend_jd_text: str) -> None:
    resp = client.post(
        "/api/v1/analyze-text",
        json={
            "resume_text": strong_resume_text,
            "job_description": backend_jd_text,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["scores"]["overall_score"] >= 70.0
    assert "Python" in data["skills"]["matched_skills"]


def test_analyze_file_endpoint_pdf_and_docx(
    strong_resume_text: str,
    backend_jd_text: str,
) -> None:
    lines = [line for line in strong_resume_text.splitlines() if line.strip()][:18]
    pdf_bytes = build_synthetic_pdf_bytes(lines)
    pdf_resp = client.post(
        "/api/v1/analyze",
        files={"file": ("synthetic.pdf", pdf_bytes, "application/pdf")},
        data={"job_description": backend_jd_text},
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.json()["filename"] == "synthetic.pdf"

    docx_bytes = build_synthetic_docx_bytes(lines)
    docx_resp = client.post(
        "/api/v1/analyze",
        files={
            "file": (
                "synthetic.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"job_description": backend_jd_text},
    )
    assert docx_resp.status_code == 200
    assert docx_resp.json()["filename"] == "synthetic.docx"


def test_analyze_file_validation_errors(backend_jd_text: str) -> None:
    bad_ext = client.post(
        "/api/v1/analyze",
        files={"file": ("notes.txt", b"hello world resume text", "text/plain")},
        data={"job_description": backend_jd_text},
    )
    assert bad_ext.status_code == 415

    short_jd = client.post(
        "/api/v1/analyze",
        files={"file": ("synthetic.pdf", build_synthetic_pdf_bytes(["Sample"]), "application/pdf")},
        data={"job_description": "short"},
    )
    assert short_jd.status_code == 422
