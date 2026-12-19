"""五家前端融合第一批：islands 替换聊天/员工列表/创建的静态契约。"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

def test_old_renderers_deleted():
    assert "function rosterHTML" not in HTML
    assert "function msgsHTML" not in HTML

def test_islands_wired():
    assert "renderRosterIsland" in HTML and "renderChatIsland" in HTML
    assert "__JARVIS_ISLANDS_START__" in HTML
    assert "JarvisIslandsBoot" in HTML

def test_create_uses_creation_drafts():
    assert "createBotDraft" in HTML and "confirmBotDraft" in HTML
    assert "discardBotDraft" in HTML

def test_workbench_sources_exist():
    for name in ("islands.tsx", "create-island.tsx", "markdown-stream-blocks.ts",
                 "transcript-follow.ts", "entry.ts"):
        assert (ROOT / "frontend/src/workbench" / name).is_file(), name
    assert (ROOT / "docs/frontend-five-comparison-20261219.md").is_file()

def test_upstream_attribution():
    src = (ROOT / "frontend/src/workbench/markdown-stream-blocks.ts").read_text(encoding="utf-8")
    assert "OpenMausBot" in src and "Apache-2.0" in src
