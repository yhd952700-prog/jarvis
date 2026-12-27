"""Beauty6 b26: second page-audit batch (connect-model/settings/permissions).

Horizontal compare measured: h2 24px and card column 760px align
across the three pages, inputs 44px; two asymmetries fixed:
advanced-panel execute keys (.jc-adv-run) rendered 48px because
.page .btn-p (ctl-modal, later, equal specificity) overrode the
declared ctl height; settings text/search inputs rendered 15px
because .page input[type=text] outranked .set-wrap input fs-14.
Connect primary pair stays ctl-modal/fs-15 as the intentional
primary-CTA tier, equal within its row. Shape unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b26_second_batch_audit_recorded():
    for marker in ("b26", "连接模型页", "设置页", "权限页", "横比"):
        assert marker in CHECKLIST, marker


def test_b26_adv_run_key_height_aligns_ctl():
    assert ".page .jc-adv-run,.ph-page .jc-adv-run{height:var(--ctl);min-height:var(--ctl)}" in INDEX


def test_b26_settings_input_font_aligns_fs14():
    assert "#view-settings .set-wrap input,#phone .set-wrap input{font-size:var(--fs-14)}" in INDEX
