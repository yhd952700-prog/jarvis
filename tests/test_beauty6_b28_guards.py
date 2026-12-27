"""Beauty6 b28: fourth page-audit batch (channels/vault/approvals).

Horizontal compare measured: three pages h2 24px at x304, section
heads 17px, vault primary CTA 48px/fs-15 one per page, approval
center expanded controls all 44px/fs-14; two asymmetries fixed:
channels status chips rendered 12px because the fs-13 chip rule
listed apps/skills/tools/vault but not channels, while every other
page chip is fs-13; mobile channels cards stayed 3-column squeezed
(~110px, status label wrapping) because the max-width:700px
single-column card rule listed skills/tools/vault but not channels,
while mobile skills/tools/apps cards are full-width single column.
Shape unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b28_fourth_batch_audit_recorded():
    for marker in ("b28", "聊天渠道页", "保险库页", "审批", "横比"):
        assert marker in CHECKLIST, marker


def test_b28_channels_chip_font_aligns_fs13():
    assert ("#view-apps .chip,#view-skills .chip,#view-tools .chip,"
            "#view-vault .chip,#view-channels .chip,#phAppsWrap .chip,"
            "#phSkillsWrap .chip,#phToolsWrap .chip,#phVaultWrap .chip,"
            "#phChannelsWrap .chip"
            "{font-size:var(--fs-13);box-sizing:border-box}") in INDEX


def test_b28_mobile_channels_cards_single_column():
    assert ("#ph-skills .cards,#ph-tools .cards,#ph-channels .cards,"
            "#skillsWrap .cards,#phSkillsWrap .cards,#toolsWrap .cards,"
            "#phToolsWrap .cards,#vaultWrap .cards,#phVaultWrap .cards,"
            "#channelsWrap .cards,#phChannelsWrap .cards"
            "{grid-template-columns:1fr}") in INDEX
