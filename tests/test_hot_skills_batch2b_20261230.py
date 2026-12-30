"""Hot skills batch2 continuation (2026-12-30): caveman + marketing bulk.

35 new non-duplicate skills from JuliusBrussee/caveman (Apache-2.0) and
coreyhaines31/marketingskills (MIT): docs only, scripts/hooks/host
references stripped, 8000-char budget, NOTICE + Chinese catalog copy.
"""
from __future__ import annotations
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CAVEMAN = "cavecrew caveman caveman-commit caveman-compress caveman-discover caveman-evidence-review caveman-explore caveman-help caveman-learn caveman-manage caveman-optimize caveman-review caveman-setup caveman-stats investigate-first lean-build megacave migration safe-refactor surgical-patch ultracave".split()
MARKETING = "ab-testing ad-creative ads ai-seo analytics aso attribution churn-prevention co-marketing community-marketing competitor-profiling competitors content-strategy conversion-tracking".split()
LANDED = {n: "JuliusBrussee/caveman" for n in CAVEMAN} | {n: "coreyhaines31/marketingskills" for n in MARKETING}
HOST_RE = re.compile(r"CLAUDE_SKILL_DIR|~/\.claude|CLAUDE_PLUGIN_ROOT|hooks:\s*\n\s+-")
def test_batch2b_bulk_landed_docs_only():
    notice = (ROOT / "skills/NOTICE.md").read_text(encoding="utf-8")
    zh = json.loads((ROOT / "scripts/skill-catalog-zh.json").read_text(encoding="utf-8"))
    assert len(LANDED) == 35
    for name, upstream in LANDED.items():
        skill_dir = ROOT / "skills" / name
        text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        assert len(text) <= 8000, (name, len(text))
        assert not HOST_RE.search(text), name
        assert f"name: {name}" in text, name
        assert name in zh and zh[name][0] and zh[name][1], name
        assert name in notice and upstream in notice, name
        for p in skill_dir.rglob("*"):
            if p.is_file():
                assert p.suffix == ".md", (name, p)
