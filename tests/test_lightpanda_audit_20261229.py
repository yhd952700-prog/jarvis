"""Lightpanda audit guard: headless engine capability verdict."""
from src.common.browser_value import (
    browser_engine_may_serve,
    judged_browser_engine,
)


def test_lightweight_serves_non_visual_tasks():
    for task in ("extract_text", "extract_dom", "extract_markdown",
                 "structured_data", "click", "fill_form"):
        assert judged_browser_engine(
            "lightweight", task, True, True) == "serve"
        assert browser_engine_may_serve(
            "lightweight", task, True, True) is True
    for task in ("screenshot", "visual_qa", "layout_check",
                 "print_pdf"):
        assert judged_browser_engine("full", task, True, True) == "serve"


def test_lightweight_never_fakes_visual_evidence():
    for task in ("screenshot", "visual_qa", "layout_check",
                 "print_pdf"):
        assert judged_browser_engine(
            "lightweight", task, True, True) == "needs_full"
        assert browser_engine_may_serve(
            "lightweight", task, True, True) is False


def test_compliance_gates_stronger_than_upstream_defaults():
    # Upstream: robots is an opt-in flag, telemetry is on by default.
    # Jarvis automated fetch refuses unless both are exact True.
    for obey, telemetry_off in ((False, True), (True, False),
                                (False, False), (1, True),
                                (True, "true"), (None, True)):
        assert judged_browser_engine(
            "lightweight", "extract_text", obey,
            telemetry_off) == "refuse"
        assert browser_engine_may_serve(
            "full", "screenshot", obey, telemetry_off) is False


def test_garbage_refuses_never_serves():
    for args in [
        (None, "extract_text", True, True),
        ("light", "extract_text", True, True),
        ("LIGHTWEIGHT", "extract_text", True, True),
        ("lightweight", None, True, True),
        ("lightweight", "scrape_everything", True, True),
        ("lightweight", "extract_text ", True, True),
        ("full", "", True, True),
        (True, "extract_text", True, True),
    ]:
        assert judged_browser_engine(*args) is None
        assert browser_engine_may_serve(*args) is False
