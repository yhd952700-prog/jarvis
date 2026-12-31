"""Skills page true invocation (Hughes 2026-12-30 five pages): backend
POST /v1/skills/{id}/run + approvals + /test already exist, but the
skills detail said scripts do not run here. The run island must call
the real authority, surface pending_approval honestly (nothing runs
before Hughes approves), and never fake a result."""
from __future__ import annotations
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"

def test_skill_run_island_calls_real_backend():
    src = (WB / "skill-run-island.tsx").read_text(encoding="utf-8")
    for frag in ["/v1/skills", "/run", "/approvals/", "/approve",
                 "/reject", "/test", "pending_approval",
                 "mountSkillRunIsland", "未连接后端", "确认前不会"]:
        assert frag in src, frag
    assert "样例" not in src

def test_skill_run_exports():
    for f in ["secondary-chunk.tsx", "secondary-loader.ts", "entry.ts"]:
        assert "mountSkillRunIsland" in (WB / f).read_text(encoding="utf-8"), f

def test_five_pages_doc_skill_run_true():
    doc = (ROOT / "docs/FIVE-PAGES-20261230.md").read_text(encoding="utf-8")
    assert "技能真调用岛" in doc
