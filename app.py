"""Streamlit dashboard entry point for ResumeIQ (cloud-ready, standalone, zero disk storage)."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from resumeiq.analyzer import analyze_resume_file, analyze_resume_text
from resumeiq.extractor import DocumentExtractionError
from resumeiq.samples import SAMPLE_JOB_DESCRIPTIONS, SYNTHETIC_RESUMES
from resumeiq.schemas import AnalysisResponse
from resumeiq.skills import get_skill_taxonomy

st.set_page_config(
    page_title="ResumeIQ – Intelligent Resume Analysis & Job Compatibility",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1200px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 60%, #2563EB 100%);
        color: #FFFFFF;
        padding: 1.6rem 2rem;
        border-radius: 14px;
        margin-bottom: 1.25rem;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
    }
    .hero-title {
        font-size: 1.9rem;
        font-weight: 700;
        margin: 0 0 0.35rem 0;
        letter-spacing: -0.02em;
    }
    .hero-subtitle {
        font-size: 0.98rem;
        color: #DBEAFE;
        margin: 0;
    }
    .privacy-note {
        background: #ECFDF5;
        border: 1px solid #A7F3D0;
        color: #065F46;
        padding: 0.7rem 1rem;
        border-radius: 10px;
        font-size: 0.9rem;
        margin-bottom: 1.1rem;
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1rem 1.15rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .kpi-label {
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748B;
        font-weight: 600;
        margin-bottom: 0.3rem;
    }
    .kpi-value {
        font-size: 1.85rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.15;
    }
    .kpi-sub {
        font-size: 0.85rem;
        color: #475569;
        margin-top: 0.25rem;
    }
    .pill-wrap {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-top: 0.4rem;
    }
    .pill {
        display: inline-block;
        padding: 0.28rem 0.68rem;
        border-radius: 999px;
        font-size: 0.83rem;
        font-weight: 600;
    }
    .pill-match {
        background: #DCFCE7;
        color: #166534;
        border: 1px solid #86EFAC;
    }
    .pill-miss {
        background: #FEE2E2;
        color: #991B1B;
        border: 1px solid #FCA5A5;
    }
    .pill-extra {
        background: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
    }
    .pill-term {
        background: #F1F5F9;
        color: #334155;
        border: 1px solid #CBD5E1;
    }
    .rec-item {
        background: #FFFFFF;
        border-left: 4px solid #2563EB;
        border-top: 1px solid #E2E8F0;
        border-right: 1px solid #E2E8F0;
        border-bottom: 1px solid #E2E8F0;
        padding: 0.75rem 1rem;
        border-radius: 8px;
        margin-bottom: 0.6rem;
        color: #1E293B;
    }
</style>
"""


def _render_pills(items: list[str], css_class: str, empty_message: str) -> None:
    if not items:
        st.caption(empty_message)
        return
    pills_html = "".join(
        f'<span class="pill {css_class}">{html.escape(item)}</span>'
        for item in items
    )
    st.markdown(f'<div class="pill-wrap">{pills_html}</div>', unsafe_allow_html=True)


def _score_color(score: float) -> str:
    if score >= 80:
        return "#16A34A"
    if score >= 60:
        return "#2563EB"
    if score >= 40:
        return "#D97706"
    return "#DC2626"


def _render_results(result: AnalysisResponse) -> None:
    scores = result.scores
    skills = result.skills
    sections = result.sections
    badge_color = _score_color(scores.overall_score)

    st.markdown("---")
    st.subheader("Compatibility & ATS Analysis Results")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Overall ATS Score</div>
                <div class="kpi-value" style="color: {badge_color};">{scores.overall_score:.1f}%</div>
                <div class="kpi-sub">{html.escape(scores.compatibility_label)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">JD Skill Match</div>
                <div class="kpi-value">{scores.skill_match_score:.1f}%</div>
                <div class="kpi-sub">{len(skills.matched_skills)} of {len(skills.jd_skills)} JD skills found</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">TF-IDF Similarity</div>
                <div class="kpi-value">{scores.tfidf_similarity_score:.1f}%</div>
                <div class="kpi-sub">Raw cosine: {scores.raw_cosine_similarity:.3f}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Structure & Impact</div>
                <div class="kpi-value">{sections.completeness_score:.0f}%</div>
                <div class="kpi-sub">{result.extracted_word_count} words · {sections.quantified_metrics_count} metrics</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Score Breakdown & Action Plan",
            "Skill Gap Analysis",
            "Section & Quality Audit",
            "REST API & Architecture",
        ]
    )

    with tab1:
        left, right = st.columns([1.05, 1.25], gap="large")
        with left:
            st.markdown("#### Transparent Weighting Breakdown")
            components = [
                ("Skill Match (40% weight)", scores.skill_match_score),
                ("TF-IDF Cosine Alignment (30% weight)", scores.tfidf_similarity_score),
                ("Section Completeness (15% weight)", scores.section_completeness_score),
                ("Impact & Action Verbs (15% weight)", scores.impact_score),
            ]
            for label, val in components:
                st.markdown(f"**{label}** — `{val:.1f}%`")
                st.progress(min(1.0, max(0.0, val / 100.0)))

            st.markdown("#### Top Overlapping TF-IDF Terms")
            _render_pills(
                scores.top_matching_terms,
                "pill-term",
                "No overlapping non-stopword terms detected.",
            )

        with right:
            st.markdown("#### Actionable Improvement Recommendations")
            for tip in result.recommendations:
                st.markdown(
                    f'<div class="rec-item">{html.escape(tip)}</div>',
                    unsafe_allow_html=True,
                )

    with tab2:
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(f"#### Matched Skills ({len(skills.matched_skills)})")
            _render_pills(skills.matched_skills, "pill-match", "No required JD skills matched.")
        with c2:
            st.markdown(f"#### Missing JD Skills ({len(skills.missing_skills)})")
            _render_pills(skills.missing_skills, "pill-miss", "No missing skills detected from JD!")
        with c3:
            st.markdown(f"#### Additional Resume Skills ({len(skills.additional_skills)})")
            _render_pills(skills.additional_skills, "pill-extra", "No extra catalog skills found.")

        if skills.by_category:
            st.write("")
            st.markdown("#### Category-Level Breakdown")
            rows = [
                {
                    "Category": cat.category,
                    "Matched": ", ".join(cat.matched) if cat.matched else "—",
                    "Missing from Resume": ", ".join(cat.missing) if cat.missing else "—",
                }
                for cat in skills.by_category
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with tab3:
        s1, s2 = st.columns(2, gap="large")
        with s1:
            st.markdown("#### Resume Section Checklist")
            section_rows = [
                {
                    "Section": sec.name,
                    "Status": "Detected" if sec.detected else "Missing",
                }
                for sec in sections.sections
            ]
            st.dataframe(pd.DataFrame(section_rows), use_container_width=True, hide_index=True)

        with s2:
            st.markdown("#### ATS Readability & Impact Signals")
            m1, m2 = st.columns(2)
            m1.metric("Word Count", sections.word_count)
            m2.metric("Action Verbs", sections.action_verb_count)
            m3, m4 = st.columns(2)
            m3.metric("Quantified Metrics", sections.quantified_metrics_count)
            m4.metric("Impact Score", f"{sections.impact_score:.1f}%")

            st.markdown("**Contact & Profile Indicators (Checked In-Memory Only)**")
            st.write(
                f"- Email detected: {'Yes' if sections.has_email else 'No'}\n"
                f"- Phone detected: {'Yes' if sections.has_phone else 'No'}\n"
                f"- Portfolio / GitHub / LinkedIn link: {'Yes' if sections.has_links else 'No'}"
            )

    with tab4:
        st.markdown("#### Layered Architecture & FastAPI Swagger Endpoints")
        st.markdown(
            """
            ResumeIQ separates its core NLP engine (`resumeiq/`) from both presentation layers:
            - **Streamlit Dashboard (`app.py`)**: Calls the Python engine directly in-process for reliable, zero-latency cloud hosting.
            - **FastAPI REST API (`api/main.py`)**: Exposes typed endpoints with interactive OpenAPI/Swagger UI at `/docs`.

            **Available Endpoints:**
            - `GET /health` — Service health & version check
            - `GET /api/v1/skills` — Supported skill taxonomy categories
            - `POST /api/v1/analyze` — Multipart `.pdf`/`.docx` upload + job description analysis
            - `POST /api/v1/analyze-text` — JSON payload analysis for raw text integration
            """
        )
        st.code(
            'curl -X POST "http://localhost:8000/api/v1/analyze" \\\n'
            '  -F "file=@synthetic_resume.pdf" \\\n'
            '  -F "job_description=Looking for Python, FastAPI, Scikit-learn, SQL, Pytest"',
            language="bash",
        )


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    st.markdown(
        """
        <div class="hero-banner">
            <div class="hero-title">ResumeIQ — Intelligent Resume Analysis & Job Compatibility</div>
            <div class="hero-subtitle">
                Explainable ATS scoring using Scikit-learn TF-IDF &amp; Cosine Similarity, structured skill-gap extraction, and section diagnostics.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="privacy-note">
            <strong>Privacy-First In-Memory Processing:</strong> Uploaded PDF/DOCX resumes are parsed strictly in RAM and discarded immediately after analysis. No files, resumes, or personal data are stored.
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "resume_text_input" not in st.session_state:
        st.session_state["resume_text_input"] = SYNTHETIC_RESUMES["Strong Python & ML Graduate (Synthetic)"]
    if "jd_text_input" not in st.session_state:
        st.session_state["jd_text_input"] = SAMPLE_JOB_DESCRIPTIONS["Python Backend & AI Engineer (Entry-Level)"]
    if "input_mode" not in st.session_state:
        st.session_state["input_mode"] = "Upload PDF / DOCX"

    with st.sidebar:
        st.header("Quick Demo Presets")
        st.caption("Load synthetic sample data (no real PII) to explore the analyzer immediately.")
        selected_resume_preset = st.selectbox(
            "Synthetic Resume Preset",
            list(SYNTHETIC_RESUMES.keys()),
        )
        selected_jd_preset = st.selectbox(
            "Target Role Preset",
            list(SAMPLE_JOB_DESCRIPTIONS.keys()),
        )
        if st.button("Load Selected Presets", use_container_width=True):
            st.session_state["resume_text_input"] = SYNTHETIC_RESUMES[selected_resume_preset]
            st.session_state["jd_text_input"] = SAMPLE_JOB_DESCRIPTIONS[selected_jd_preset]
            st.session_state["input_mode"] = "Paste or Use Synthetic Text"
            st.rerun()

        st.markdown("---")
        st.header("Scoring Formula")
        st.markdown(
            "- **40%** Skill Match Ratio\n"
            "- **30%** TF-IDF Cosine Similarity\n"
            "- **15%** Resume Section Completeness\n"
            "- **15%** Action Verbs & Quantified Impact"
        )
        taxonomy = get_skill_taxonomy()
        total_skills = sum(len(v) for v in taxonomy.values())
        st.caption(f"Tracks {total_skills} normalized technical & engineering skills across {len(taxonomy)} categories.")

    left_col, right_col = st.columns(2, gap="large")

    with left_col:
        st.subheader("1. Candidate Resume")
        input_mode = st.radio(
            "Choose Resume Input Method",
            ["Upload PDF / DOCX", "Paste or Use Synthetic Text"],
            horizontal=True,
            key="input_mode",
        )
        uploaded_file = None
        if input_mode == "Upload PDF / DOCX":
            uploaded_file = st.file_uploader(
                "Upload Resume (.pdf or .docx, max 5 MB)",
                type=["pdf", "docx"],
            )
        else:
            st.text_area(
                "Resume Text",
                key="resume_text_input",
                height=260,
                placeholder="Paste plain resume text or load a synthetic sample from the sidebar...",
            )

    with right_col:
        st.subheader("2. Target Job Description")
        st.text_area(
            "Job Description",
            key="jd_text_input",
            height=305,
            placeholder="Paste the target job description here...",
        )

    analyze_clicked = st.button("Analyze Job Compatibility", type="primary", use_container_width=True)

    if analyze_clicked:
        jd_text = st.session_state.get("jd_text_input", "").strip()
        if len(jd_text) < 20:
            st.error("Please enter a job description with at least 20 characters.")
            return

        try:
            if input_mode == "Upload PDF / DOCX":
                if uploaded_file is None:
                    st.warning("Please upload a .pdf or .docx resume file, or switch to 'Paste or Use Synthetic Text'.")
                    return
                result = analyze_resume_file(
                    file_bytes=uploaded_file.getvalue(),
                    filename=uploaded_file.name,
                    job_description=jd_text,
                )
            else:
                resume_text = st.session_state.get("resume_text_input", "").strip()
                if len(resume_text) < 30:
                    st.error("Please provide at least 30 characters of resume text.")
                    return
                result = analyze_resume_text(
                    resume_text=resume_text,
                    job_description=jd_text,
                )

            _render_results(result)
        except DocumentExtractionError as exc:
            st.error(exc.message)
        except ValueError as exc:
            st.error(str(exc))


if __name__ == "__main__":
    main()
