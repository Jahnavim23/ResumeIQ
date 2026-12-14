# ResumeIQ – Intelligent Resume Analysis & Job Compatibility System

**Live Demo:** https://resumeiq-jahnavi.streamlit.app  
**GitHub Repository:** https://github.com/Jahnavim23/ResumeIQ

**ResumeIQ** is an original, privacy-first ATS compatibility and skill-gap analysis platform built with **Python**, **FastAPI**, **Streamlit**, and **Scikit-learn**. It parses PDF and DOCX resumes strictly in memory, extracts normalized technical skills, evaluates structural ATS quality, and computes an explainable job compatibility score using **TF-IDF vectorization and cosine similarity** — with zero paid AI APIs, zero external database dependencies, and zero persistent storage of user resumes.

---

## Key Features

- **In-Memory PDF & DOCX Parsing**: Extracts text cleanly from `.pdf` (`pypdf`) and `.docx` paragraphs + tables (`python-docx`) with strict file-type, header, and size validation (`<= 5 MB`). Uploaded resumes are never saved to disk.
- **TF-IDF & Cosine Similarity Scoring**: Uses Scikit-learn `TfidfVectorizer` (unigrams + bigrams, English stop-word filtering, sublinear TF) and `cosine_similarity` to quantify lexical and domain alignment between a resume and target job description, highlighting the top overlapping terms.
- **Skill Extraction & Gap Analysis**: Matches 65+ canonical technical and engineering skills across 7 categories using boundary-aware normalization (e.g., `sklearn` -> `Scikit-learn`, `postgres` -> `PostgreSQL`), separating **Matched Skills**, **Missing JD Skills**, and **Additional Resume Skills**.
- **Resume Section & Impact Audit**: Detects standard ATS sections (`Summary`, `Skills`, `Experience`, `Projects`, `Education`, `Certifications`), contact indicators, action verbs, and quantified achievement metrics.
- **Transparent ATS Score Breakdown**:
  - **40%** JD Skill Match Ratio
  - **30%** TF-IDF Cosine Similarity
  - **15%** Resume Section Completeness
  - **15%** Action Verbs & Quantified Impact
- **Dual Interface**:
  - **Streamlit Dashboard (`app.py`)**: Interactive, responsive web UI ready for free Streamlit Community Cloud hosting.
  - **FastAPI REST API (`api/main.py`)**: Typed REST endpoints with interactive OpenAPI/Swagger documentation at `/docs`.
- **Automated Quality & CI**: Synthetic `pytest` suite (zero real PII) + GitHub Actions CI pipeline across Python 3.11 and 3.12.

---

## System Architecture

```text
+-------------------------------------------------------------------+
|                     Presentation / Access Layer                   |
|                                                                   |
|   +----------------------------+   +--------------------------+   |
|   |  Streamlit Web Dashboard   |   |  FastAPI REST Service    |   |
|   |         (app.py)           |   |      (api/main.py)       |   |
|   |  - PDF/DOCX Upload UI      |   |  - /health               |   |
|   |  - Synthetic Demo Presets  |   |  - /api/v1/skills        |   |
|   |  - Score & Skill Gap Tabs  |   |  - /api/v1/analyze       |   |
|   +-------------+--------------+   |  - /api/v1/analyze-text  |   |
|                 |                  |  - Swagger UI (/docs)    |   |
|                 |                  +------------+-------------+   |
+-----------------|-------------------------------|-----------------+
                  |                               |
                  v                               v
+-------------------------------------------------------------------+
|                   Core NLP Engine (resumeiq/)                     |
|                                                                   |
|  analyzer.py  --> orchestrates end-to-end pipeline                |
|  extractor.py --> in-memory PDF/DOCX parsing & validation         |
|  skills.py    --> regex taxonomy & skill gap comparison           |
|  sections.py  --> section headings, action verbs, metrics audit   |
|  scorer.py    --> Scikit-learn TF-IDF + Cosine + recommendations  |
|  schemas.py   --> Pydantic v2 request/response contracts          |
+-------------------------------------------------------------------+
```

---

## Project Structure

```text
ResumeIQ/
├── .github/workflows/ci.yml   # GitHub Actions pytest + import checks
├── .streamlit/config.toml     # Streamlit theme & headless cloud config
├── api/
│   └── main.py                # FastAPI REST API + Swagger docs
├── resumeiq/
│   ├── analyzer.py            # End-to-end analysis orchestrator
│   ├── extractor.py           # In-memory PDF/DOCX parser & validator
│   ├── samples.py             # Synthetic demo resumes & job descriptions
│   ├── schemas.py             # Pydantic data models
│   ├── scorer.py              # TF-IDF cosine similarity & ATS scoring
│   ├── sections.py            # Section, action-verb, and impact audit
│   └── skills.py              # Skill taxonomy & gap analysis
├── tests/                     # Automated pytest suite (synthetic fixtures)
├── app.py                     # Standalone Streamlit Cloud dashboard
├── requirements.txt           # Pinned compatible dependencies
└── README.md
```

---

## Local Setup & Running

### 1. Clone the repository

```bash
git clone https://github.com/Jahnavim23/ResumeIQ.git
cd ResumeIQ
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Run the Streamlit Dashboard

```bash
streamlit run app.py
```

### 4. Run the FastAPI REST API (Swagger Docs)

```bash
uvicorn api.main:app --reload
```

Open interactive Swagger UI at `http://127.0.0.1:8000/docs`.

### 5. Run Automated Tests

```bash
pytest -v
```

---

## Privacy & Security Design

- Uploaded `.pdf` and `.docx` files are read into `bytes` in memory (`io.BytesIO`) and discarded immediately after scoring.
- No files are written to disk, and no database or third-party LLM API receives candidate resume data.
- All automated tests and built-in demo presets use **100% synthetic data**.

---

## Free Deployment on Streamlit Community Cloud

1. Push this repository to `https://github.com/Jahnavim23/ResumeIQ` (`main` branch).
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub.
3. Click **Create app** and enter:
   - **Repository**: `Jahnavim23/ResumeIQ`
   - **Branch**: `main`
   - **Main file path**: `app.py`
   - **App URL**: `resumeiq-jahnavi` (`https://resumeiq-jahnavi.streamlit.app`)
   - **Python version (Advanced settings)**: `3.12`
4. Click **Deploy**.
