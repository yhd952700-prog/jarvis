"""Five pages contract (Hughes 2026-12-30 11:40): connect-apps / skills /
tools / chat-channels completed truly + new memory/knowledge page inside
the existing entry system; three zones / four top entries unchanged.
Catalogue growth is not completion: each page states true/pending honestly
in docs/FIVE-PAGES-20261230.md and backend routes must exist."""
from __future__ import annotations
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_five_pages_doc_honest_states():
    doc = (ROOT / "docs/FIVE-PAGES-20261230.md").read_text(encoding="utf-8")
    for page in ["连接应用", "技能", "工具", "聊天渠道", "记忆/知识"]:
        assert page in doc, page
    for honest in ["真账号未连", "真后端未切换", "真收发待真后端切换", "claude-mem/graphify/hindsight 未真接"]:
        assert honest in doc, honest
    assert "三区四入口不动" in doc

def test_memory_backend_crud_routes_exist():
    src = (ROOT / "src/gateway/account_memory.py").read_text(encoding="utf-8")
    for route in ['@router.get("/entries")', '@router.post("/entries", status_code=201)',
                  '@router.patch("/entries/{entry_id}")', '@router.delete("/entries/{entry_id}")',
                  '@router.get("/search")', '@router.post("/export")']:
        assert route in src, route

def test_channels_and_catalogs_exist():
    ch = (ROOT / "src/gateway/channels.py").read_text(encoding="utf-8")
    assert '"/v1/channels"' in ch or "/v1/channels" in ch
    assert (ROOT / "frontend/src/workbench/apps-island.tsx").is_file()
    assert (ROOT / "frontend/src/workbench/skills-island.tsx").is_file()
    assert (ROOT / "frontend/src/workbench/skill-catalog.ts").is_file()
    assert (ROOT / "frontend/src/workbench/tool-catalog.ts").is_file()
