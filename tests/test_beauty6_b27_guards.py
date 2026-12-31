"""Beauty6 b27: third page-audit batch (skills/tools/connect-apps).

Horizontal compare measured: h2 24px, section heads 17px at x304,
skills/tools card grid identical 316x156, primary CTA 48px/fs-15
one per page; two asymmetries fixed: advanced-panel execute keys
(.jc-adv-run) in skills/tools rendered 48px because the ID-scoped
#view-skills .btn-p rule (ctl-modal, for the primary CTA) also
caught them, while settings execute keys are 44px; skills/apps
search inputs rendered 15px (.page input[type=search]) while every
other input on the three pages is fs-14. Shape unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b27_third_batch_audit_recorded():
    for marker in ("b27", "技能页", "工具页", "连接应用页", "横比"):
        assert marker in CHECKLIST, marker


def test_b27_adv_run_key_height_aligns_ctl():
    assert ("#view-skills .jc-adv-run,#view-tools .jc-adv-run,"
            "#view-apps .jc-adv-run,#view-vault .jc-adv-run,"
            "#phSkillsWrap .jc-adv-run,#phToolsWrap .jc-adv-run,"
            "#phAppsWrap .jc-adv-run,#phVaultWrap .jc-adv-run"
            "{height:var(--ctl);min-height:var(--ctl)}") in INDEX


def test_b27_search_input_font_aligns_fs14():
    assert ("#view-skills .jc-sk-q,#view-apps .jc-apps-q,"
            "#phSkillsWrap .jc-sk-q,#phAppsWrap .jc-apps-q"
            "{font-size:var(--fs-14)}") in INDEX
