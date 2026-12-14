"""Smoke test for the Streamlit dashboard using Streamlit's AppTest runner."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_streamlit_dashboard_renders_and_analyzes_synthetic_preset() -> None:
    at = AppTest.from_file(str(APP_PATH))
    at.run(timeout=15)
    assert not at.exception

    # Switch to synthetic text mode and trigger analysis.
    at.radio(key="input_mode").set_value("Paste or Use Synthetic Text").run(timeout=15)
    analyze_btn = next(btn for btn in at.button if btn.label == "Analyze Job Compatibility")
    analyze_btn.click().run(timeout=15)

    assert not at.exception
    assert not at.error
    subheaders = [s.value for s in at.subheader]
    assert "Compatibility & ATS Analysis Results" in subheaders
