"""Smoke test of the Streamlit dashboard with Streamlit's headless AppTest runner."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_dashboard_renders_in_business_and_clock_time():
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    business_wait = at.metric[2].value
    at.sidebar.toggle[0].set_value(False).run()
    assert not at.exception
    assert at.metric[2].value != business_wait  # clock time adds nights and weekends to the waits
