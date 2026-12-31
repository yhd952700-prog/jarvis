"""beauty6-b53 guards: mascot motion everywhere, remaining gaps.

Hughes 2026-12-27: besides the 3D office, every place the mascot
family appears must move by real status. mascot-3d bound the island
renderers and the host-wire batch supplied status for space
members / notify / profile. Remaining static spots this batch
closes: team computer rows (no status in snapshot or renderer),
profile avatar picker selected preview, and av-anim-idle itself
(animation:none, so every idle mascot was frozen while the Living
stage idle breathes). Idle now breathes; prefers-reduced-motion
stills every av-anim state. Host wiring from the earlier batches
must not regress.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def src(name):
    return (WB / name).read_text(encoding="utf-8")


def test_team_rows_move_by_real_status():
    c = src("computer-island.tsx")
    assert 'className={"face av-anim-" + x.status}' in c
    assert "status: string; statusLabel: string; avatarSrc" in c
    assert "status:statusOf(x),statusLabel:STATES[statusOf(x)].n" in HOST


def test_profile_picker_preview_breathes_honest_idle():
    p = src("profile-island.tsx")
    assert 'f.avatarId === a.id ? " sel av-anim-idle"' in p


def test_idle_breathes_and_reduced_motion_stills_all():
    assert ".av-anim-idle img{animation:breathe" in HOST
    assert ".av-anim-idle img{animation:none}" not in HOST
    i = HOST.index(".av-anim-idle img{animation:breathe")
    seg = HOST[i:i + 1600]
    assert "prefers-reduced-motion" in seg


def test_earlier_mascot_motion_wiring_not_regressed():
    s = src("islands.tsx")
    assert 'className={"mav av-anim-" + (e ? e.status : "idle")}' in s
    assert "status:statusOf(emp(id))" in HOST
    assert "status:o.status" in HOST
    assert "status:statusOf(e),statusLabel:" in HOST
