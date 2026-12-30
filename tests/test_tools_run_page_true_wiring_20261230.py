"""Tools page true run (Hughes 2026-12-30 five pages): backend
GET /v1/text-tools/catalog + POST /v1/text-tools/run/{id} already
exist (text_tools_api single authority, example fields included),
but the five-pages tools surface had no island calling them, so
running a tool was a menu photo. The island must list the real
catalog (live count, no pinned rows), run for real with the
backend example fields, and surface 400/503 honestly, never fake
a result."""
from __future__ import annotations
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"

def test_tools_run_island_calls_real_backend():
    src = (WB / "tools-run-island.tsx").read_text(encoding="utf-8")
    for frag in ["/v1/text-tools/catalog", "/v1/text-tools/run/",
                 "example_text", "example_options",
                 "mountToolsRunIsland", "未连接后端",
                 "算不了不假装"]:
        assert frag in src, frag
    assert "样例" not in src

def test_tools_run_exports():
    for f in ["secondary-chunk.tsx", "secondary-loader.ts", "entry.ts"]:
        assert "mountToolsRunIsland" in (WB / f).read_text(encoding="utf-8"), f

def test_five_pages_doc_tools_true():
    doc = (ROOT / "docs/FIVE-PAGES-20261230.md").read_text(encoding="utf-8")
    assert "工具真运行岛" in doc
