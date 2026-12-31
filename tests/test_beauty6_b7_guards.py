"""Beauty6 b7: empty-state comp toggle must sit in chat header,
not stretch as a full-width pill at main grid bottom (probe
2026-12-26 desktop screenshot). Remaining windows dual-end
true-click overflow0; keyboard focus ring visible."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOST=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
def test_b7_comp_toggle_always_in_header():
    assert "if(_bt)_ca.appendChild(_bt)/* beauty6-b7" in HOST
def test_b7_focus_ring():
    assert ".comp-toggle:focus-visible{outline:2px solid var(--focus-ring)" in HOST
