"""beauty6-b73: skills page per Hughes taste spec (screenshot).

English categories translated, English slug row gone, card wall
calmer, switch not duplicated by 已启用, 详情 ghost-small, MCP
jargon out of visible copy, intro shortened, bg not beige-grey.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean/index.html"
SRC = ROOT / "frontend/src/workbench/skills-island.tsx"


def test_categories_chinese_first():
    src = SRC.read_text(encoding="utf-8")
    for en, zh in (("design", "设计"), ("product", "产品"),
                   ("creative", "创意")):
        assert f'{en}: "{zh}"' in src, en


def test_slug_row_and_duplicate_status_gone():
    src = SRC.read_text(encoding="utf-8")
    assert "jc-skill-en" not in src
    # builtin foot: switch already says on/off, no 已启用 duplicate
    foot = src.split("jc-builtin-foot", 1)[1].split("</div>", 1)[0]
    assert "已启用" not in foot and "onLabel" not in foot


def test_mcp_jargon_and_long_intro_out():
    src = SRC.read_text(encoding="utf-8")
    for s in ("外部工具接口（MCP）", "删除 MCP 服务", "编辑 MCP 服务",
              "添加 MCP 服务", "你派活时员工会自动调用，不用逐个点"):
        assert s not in src, s
    assert "外部工具接口" in src


def test_host_skills_taste_css():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b73" in host
    css = host.split("beauty6-b73", 1)[1].split("</style>", 1)[0]
    assert "#view-skills" in css and "color-mix" in css
    assert ".jc-builtin-detail" in css
    assert ".jc-skill-card" in css


def test_empty_comp_one_line():
    host = HOST.read_text(encoding="utf-8")
    seg = host.split("function renderEmptyComp", 1)[1].split(
        "function renderComputerIsland", 1)[0]
    assert "还没有员工，创建后这里是他的电脑。" in seg
    assert "＋ 创建员工" in seg and "openCreate()" in seg
    for gone in ("act-off", "acts-note", "团队电脑区", "电脑未连接"):
        assert gone not in seg, gone
