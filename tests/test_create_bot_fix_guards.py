"""Create-Bot 7 findings fix guards (2026-12-26 audit register).

Source-level guards: each audit finding maps to a marker in the
create island / host bridge so a revert turns red.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISLAND = (ROOT / "frontend/src/workbench/create-island.tsx").read_text(
    encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_1_second_bot_avatar_skips_used():
    assert "usedAvatarIds" in ISLAND
    assert "usedAvatarIds" in HOST


def test_2_group_names_do_not_overpromise():
    assert '"技能与插件"' in ISLAND
    assert '"协作"' in ISLAND
    assert '"用量提醒"' in ISLAND
    assert "协作与通知" not in ISLAND
    assert "预算与限制" not in ISLAND


def test_3_collab_default_fits_ceo_and_no_space():
    assert '"selected"' in ISLAND
    assert "按名单协作" in ISLAND


def test_4_member_plugins_default_off():
    assert 'plugins: first ? "on" : "off"' in ISLAND  # ci16 b16 split
    assert 'mcp: first ? "on" : "off"' in ISLAND


def test_5_single_model_option_has_hint():
    assert "还没有已连接的模型" in ISLAND
    assert "备用模型" in ISLAND


def test_6_reporting_line_and_default_summary():
    assert "你 → CEO" not in ISLAND  # CEO reports to Hughes, own line
    assert "CEO → Hughes" in ISLAND
    assert "高级设置（默认：" in ISLAND


def test_7_ceo_form_no_random_name():
    assert "{!first && (" in ISLAND
