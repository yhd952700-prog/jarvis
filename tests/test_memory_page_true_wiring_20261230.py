"""Memory/knowledge page true wiring (Hughes 2026-12-30 11:40/11:55):
preview with hard-coded rows was rejected; the page must call the real
/v1/memory CRUD, live in the bottom entry menu as the fifth entry,
and export through secondary chunk/loader/entry. No pinned counts."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"

def test_memory_island_calls_real_crud():
    src = (WB / "memory-island.tsx").read_text(encoding="utf-8")
    for frag in ["/v1/memory/entries", '"PATCH"', '"DELETE"', '"POST"',
                 "mountMemoryIsland", "未连接后端"]:
        assert frag in src, frag
    assert "样例" not in src

def test_memory_entry_in_bottom_menu_and_exports():
    menus = (WB / "menus-island.tsx").read_text(encoding="utf-8")
    assert '"memory", "记忆·知识"' in menus
    assert "mountMemoryIsland" in (WB / "secondary-chunk.tsx").read_text(encoding="utf-8")
    assert "mountMemoryIsland" in (WB / "secondary-loader.ts").read_text(encoding="utf-8")
    assert "mountMemoryIsland" in (WB / "entry.ts").read_text(encoding="utf-8")

def test_five_pages_doc_no_pinned_counts():
    doc = (ROOT / "docs/FIVE-PAGES-20261230.md").read_text(encoding="utf-8")
    for stale in ["668", "727", "86 入口", "88"]:
        assert stale not in doc, stale
    assert "记忆岛真接" in doc
