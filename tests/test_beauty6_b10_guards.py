"""Beauty6 b10: 工具改名 + 聊天渠道单独页 (Hughes 18:39).
Tools page is browser/computer/files/terminal gear, named 工具;
chat channels (16 official) own page 管对话, bridges default off."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MENUS=(ROOT/"frontend/src/workbench/menus-island.tsx").read_text(encoding="utf-8")
SKILLS=(ROOT/"frontend/src/workbench/skills-island.tsx").read_text(encoding="utf-8")
HOST=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
def test_b10_menu_rename_and_channels():
    assert '["tools", "工具"' in MENUS
    assert '["channels", "聊天渠道"' in MENUS
    assert "聊天工具" not in MENUS and "聊天工具" not in SKILLS
def test_b10_tools_copy():
    # b75 taste: one explanation once, long copy gone
    assert "工具管干活的家伙" not in SKILLS
def test_b10_channels_views():
    assert 'id="view-channels"' in HOST and 'id="ph-channels"' in HOST
    assert "聊天渠道管对话" in HOST and '"官方渠道"' in HOST  # b15: count computed from backend registry (16 official, guard b15)
    assert "非官方桥（默认关）" in HOST
    for n in ("WhatsApp 企业","Telegram","企业微信","Zalo"):
        assert n in HOST
def test_b10_host_titles():
    # ci55: h2 titles deduped into crumb LABELS (one explanation once)
    assert 'tools:"工具"' in HOST and 'channels:"聊天渠道"' in HOST
def test_b10_skill_catalog_122():
    cat=(ROOT/"frontend/src/workbench/skill-catalog.ts").read_text(encoding="utf-8")
    import json as _j; assert len(_j.loads(cat[cat.find('= [')+2:cat.rfind(']')+1]))==len(list((ROOT/'skills').glob('*/SKILL.md')))
    assert "全部技能（{SKILL_CATALOG.length} 个）" in SKILLS  # b22 Hughes批改名
def test_b10_tool_catalog():
    cat=(ROOT/"frontend/src/workbench/tool-catalog.ts").read_text(encoding="utf-8")
    assert "video_generate" in cat and "image_generate" in cat
    assert "全部工具目录（{TOOL_CATALOG.length} 个）" in SKILLS
def test_b10_space_filter_string():
    assert "已切换到空间" in HOST
    assert 'String(e.companyId||"")===String(window._spaceFilter)' in HOST
