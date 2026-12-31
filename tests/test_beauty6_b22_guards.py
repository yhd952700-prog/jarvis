"""Beauty6 b22: skills page rearranged + colour收三下 (Hughes批).

Skills page: 常用能力 8大类压矮开关分清 / 全部技能分类标签+搜索
中英文 / 一屏加载 / 中文名大字英文小字中文一句话不截断 /
删本机目录重复标签 / 卡高统一 / 新建按钮收色. Colour: 背景浅灰
压一档 / 灰按钮提对比 / 状态色统一. Shape unchanged.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISLAND = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
GEN = (ROOT / "scripts/generate_skill_catalog.py").read_text(
    encoding="utf-8")


def test_b22_skills_page_structure():
    assert 'title="常用能力"' in ISLAND
    assert "全部技能（{SKILL_CATALOG.length} 个）" in ISLAND
    assert "本地技能库" not in ISLAND
    assert "本机目录" not in ISLAND.split("全部技能")[1].split(
        "snap.tab === \"tools\"")[0]
    # Category tabs + one-screen loading with load-more.
    assert "jc-skill-cats" in ISLAND
    assert "显示更多" in ISLAND
    assert "SKILL_PAGE" in ISLAND
    # Chinese name big, English small, Chinese one-liner.
    assert "jc-skill-zh" in ISLAND
    # b73/b75 taste: English slug line removed, Chinese only
    assert "jc-skill-en" not in ISLAND
    assert "c[3]" in ISLAND and "c[4]" in ISLAND
    # Search matches Chinese too.
    assert "c[3] + c[4]" in ISLAND
    # New-skill button inline, not full-width heavy.
    assert "jc-btn-inline" in ISLAND


def test_b22_catalog_zh_complete():
    zh = json.loads((ROOT / "scripts/skill-catalog-zh.json").read_text(
        encoding="utf-8"))
    catalog = (ROOT / "frontend/src/workbench/skill-catalog.ts").read_text(
        encoding="utf-8")
    entries = json.loads(catalog[catalog.index("=") + 1:].strip()
                         .rstrip(";"))
    assert len(entries) >= 400
    for name, _cat, _desc, zh_name, zh_desc in entries:
        assert zh_name and any("\u4e00" <= ch <= "\u9fff"
                               for ch in zh_name), name
        assert zh_desc.endswith("。") and len(zh_desc) <= 80, name
        assert zh[name] == [zh_name, zh_desc], name
    # Generator fails loudly when a skill lacks Chinese copy.
    assert "skill-catalog-zh.json" in GEN
    assert "missing Chinese" in GEN


def test_b22_colour_three():
    # Background one step deeper warm grey, cards stay white.
    assert "--paper:#f4f6f8" in INDEX  # ci55 fresh light theme supersedes warm grey
    assert "--raised:#ffffff" in INDEX
    # Grey buttons/chips stronger contrast.
    assert ".chip{display:inline-flex" in INDEX
    assert "border:1px solid var(--border-strong);background:var(--panel);color:var(--ink2)" in INDEX
    # Unified status colours.
    for cls in (".chip-ok", ".chip-off", ".chip-warn", ".chip-err"):
        assert cls in INDEX, cls
    assert "chip-ok" in ISLAND and "chip-off" in ISLAND
    # Uniform skill card height + compact builtin cards.
    assert ".jc-skill-card" in INDEX
    assert ".jc-builtin-compact" in INDEX
