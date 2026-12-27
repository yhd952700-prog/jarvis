"""Beauty6 b33: per-page audit batch 8 (mobile nav / dark / English),
design-spec horizontal compare, shape unchanged.

Measured before (mobile bottom nav true-click menu/apps/bell in light,
dark, English; desktop dark+English): bottom keys 44x52 ctl-lg aligned,
dark body bg/text flip correctly, overflow 0. Asymmetries: mobile head
keys (space select / search / create) 40px tall vs ctl 44 tier used by
every other key; English mobile welcome ::before copy stays Chinese
(desktop welcome translates); English "Notifications" bottom label is
wider than its 44px key and spills.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b33_audit_batch_recorded():
    for marker in ("b33", "手机导航", "深色", "英文"):
        assert marker in CHECKLIST, marker


def test_b33_mobile_head_keys_ctl_tier():
    assert ("body.mobile .ph-head .space-sel,body.mobile .ph-head .jc-search-btn,"
            "body.mobile .ph-head .create-plus{min-height:var(--ctl);height:var(--ctl)}") in INDEX


def test_b33_english_mobile_welcome_and_bell_label():
    assert 'html[lang=en] body.mobile .roster-empty-note::before{content:"Welcome to Jarvis' in INDEX
    assert "html[lang=en] body.mobile .ph-foot .jc-bell{min-width:76px;width:76px}" in INDEX
