import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.common.hyperframes_status import hyperframes_status, validate_composition

def test_status_pinned_no_render():
    s = hyperframes_status()
    assert s["provider"] == "@hyperframes/parsers"
    assert s["pinned_version"] == "0.10.83"
    assert s["licence"] == "Apache-2.0"
    assert s["renders_video"] is False
    assert s["launches_browser"] is False

def test_validate_fail_closed_or_real():
    r = validate_composition("<p>junk</p>")
    assert r["available"] in (True, False)
    if r["available"]:
        assert r["valid"] is False and r["errors"]
    else:
        assert r["valid"] is None and r["note"]
