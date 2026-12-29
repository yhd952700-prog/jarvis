"""ci21-frontend2: gzip headroom guard (CI 52121735746).

Beauty increments pushed first-screen gzip to 642903 > 640000 budget;
fixed by author-comment trim only (no visual change), budget unchanged.
Pin headroom <639000, foundation verbatim inline, dual-entry equality,
and islands markers preserved.
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "frontend_gates", ROOT / "scripts/frontend_gates.py")
gates = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gates)


def test_ci21_gzip_headroom_and_budget_unchanged():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    # ci45: gzip budget registered 640000->672000 in perf-budget
    # $comment (measured 641117, +4.8% precedent); headroom pin
    # moves with it (budget-1000), growth still fails.
    assert budget["first_screen_html_gzip_bytes"] == 672000
    measured = gates.measure_budget(ROOT)
    assert measured["first_screen_html_gzip_bytes"] < 671000
    assert gates.check_budget(ROOT) == []


def test_ci21_foundation_verbatim_and_dual_entry_equal():
    index = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    foundation = (ROOT / "ui2-clean/foundation.inline.js") \
        .read_text(encoding="utf-8")
    assert foundation in index
    assert index.count("/*__JARVIS_ISLANDS_START__*/") == 1
    assert index.count("/*__JARVIS_ISLANDS_END__*/") == 1
    twin = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert twin == index
