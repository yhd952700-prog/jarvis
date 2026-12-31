"""beauty6-b51 guards: long-open hidden-page polling waste.

Defect (30类 长开性能): three host intervals kept working while the page
was hidden (minimised / other tab / overnight) — the 600ms 3D-button
placement scan, the 1500ms 3D office snapshot/render poll, and the 30s
host-health network poll. Sibling polls (pending reminders, pair sync)
already skip when document.hidden; these three did not, so a workbench
left open overnight burned CPU and hit the backend for nobody.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_3d_button_placement_skips_hidden():
    start = INDEX.index('btn.onclick=showOverview;document.body.appendChild(btn);')
    seg = INDEX[start:start + 400]
    assert "setInterval(function(){" in seg
    assert "if(document.hidden)return;" in seg


def test_3d_office_poll_skips_hidden():
    start = INDEX.index("poll=setInterval(function(){")
    seg = INDEX[start:start + 400]
    assert "if(document.hidden)return;" in seg
    assert "handle.update(s)" in seg


def test_host_health_poll_skips_hidden():
    start = INDEX.index("function p35fHealthTick(){")
    seg = INDEX[start:start + 300]
    assert "document.hidden" in seg
    # guard must run before the network call
    assert seg.index("document.hidden") < seg.index("A.healthBar()")


def test_hidden_guards_do_not_kill_intervals():
    # skip-one-tick only: no clearInterval added to these three polls, so
    # returning to the tab resumes on the next tick without a restart path
    start = INDEX.index('btn.onclick=showOverview;document.body.appendChild(btn);')
    assert "clearInterval" not in INDEX[start:start + 900]
