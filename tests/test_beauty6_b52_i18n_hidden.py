"""beauty6-b52 guards: English i18n follow-scan hidden-page waste.

Defect (30类 长开性能, b51 明示残留): English mode runs a 250ms
full-DOM applyTo scan to follow async host renders. While the page is
hidden (minimised / other tab / overnight) nobody sees the result, yet
the scan kept burning CPU 4x/second. b51 fixed the three host polls;
this i18n timer lives in the islands build chain and was left over.
Fix: skip the tick while document.hidden (timer stays alive, next
visible tick resumes) and re-apply immediately on visibility return
so the returning user never sees a Chinese flash.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
I18N = (ROOT / "frontend/src/workbench/i18n.ts").read_text(encoding="utf-8")


def test_follow_timer_skips_hidden_tick():
    start = I18N.index("function startFollow()")
    seg = I18N[start:start + 700]
    assert "setInterval" in seg
    assert "document.hidden" in seg
    # guard must run before the full-DOM scan
    assert seg.index("document.hidden") < seg.index("applyTo(document)")


def test_visibility_return_reapplies_immediately():
    assert "visibilitychange" in I18N
    start = I18N.index("visibilitychange")
    seg = I18N[start:start + 400]
    assert "document.hidden" in seg
    assert "applyTo(document)" in seg


def test_hidden_skip_does_not_kill_timer():
    # skip-one-tick only: startFollow must not clearInterval on hidden,
    # so returning to the tab resumes without a restart path
    start = I18N.index("function startFollow()")
    seg = I18N[start:I18N.index("function stopFollow()")]
    assert "clearInterval" not in seg
