"""Beauty6 b34: per-page audit batch 9 (boot / mascot space / 3D),
design-spec horizontal compare, shape unchanged.

Measured before (desktop+mobile true-click skip boot, menu->org,
3D overview open/close): boot skip 44px/fs-14 aligned, 14 mascots
present; stage actor 98/82px, body 64/54 tier. Asymmetries: mobile
boot scene/role fs-10 and work fs-9 (desktop work 11.7) below the
fs-12 floor; mascot stage head fs-13 vs card h3 fs-15 and zone /
bubble / state fs-12 vs chip fs-13; 3D brand fs-13, live chip
32px/fs-12, close/create keys fs-13 vs ctl fs-14, entry key and
empty-state body inherit fs-16.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b34_audit_batch_recorded():
    for marker in ("b34", "开机动画", "吉祥物", "3D"):
        assert marker in CHECKLIST, marker


def test_b34_boot_small_text_floor():
    assert ("#jarvis-boot.jb5-boot .jb5-bands .jb5-scene,"
            "#jarvis-boot.jb5-boot .jb5-bands .jb5-role,"
            "#jarvis-boot.jb5-boot .jb5-bands .jb5-work"
            "{font-size:var(--fs-12)}") in INDEX
    assert ("#jarvis-boot.jb5-boot div.jb5-status"
            "{font-size:var(--fs-13)}") in INDEX


def test_b34_mascot_stage_and_3d_tiers():
    assert (".ls-stage .ls-stage-h{font-size:var(--fs-15)}"
            ".ls-stage .ls-stage-h small{font-size:var(--fs-13)}") in INDEX
    assert (".ls-stage .ls-zone-h,.ls-stage .ls-bubble,"
            ".ls-stage .ls-state{font-size:var(--fs-13)}") in INDEX
    assert "#jcLiving3DBtn{font-size:var(--fs-14)}" in INDEX
    assert ("#jcLiving3D .jcL3Top .jcL3Brand{font-size:var(--fs-15)}"
            "#jcLiving3D .jcL3Top .jcL3Chip{min-height:var(--ctl);"
            "font-size:var(--fs-13)}") in INDEX
    assert ("#jcLiving3D .jcL3Top button,#jcLiving3D #jcL3Cards button"
            "{font-size:var(--fs-14)}") in INDEX
    assert "#jcLiving3D #jcL3Cards p{font-size:var(--fs-14)}" in INDEX
