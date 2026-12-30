"""Hot skills batch2, one landed skill per house (2026-12-30).

Hughes approved agency-agents / ui-ux-pro-max / taste-skill / impeccable /
caveman / marketingskills / graphify / spec-kit / claude-mem / archify /
open-design / Understand-Anything / hindsight / BMAD. Impeccable and
archify already landed earlier; this batch lands one new non-duplicate
skill for each of the other twelve houses into skills/*/SKILL.md:
docs only, scripts/hooks/host references stripped, 8000-char budget,
registered in skills/NOTICE.md, Chinese catalog copy present.
"""
from __future__ import annotations
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANDED = {
    "agency-backend-architect": "msitarzewski/agency-agents",
    "brand": "nextlevelbuilder/ui-ux-pro-max-skill",
    "taste-mascot": "Leonxlnx/taste-skill",
    "verify-and-stop": "JuliusBrussee/caveman",
    "cold-email": "coreyhaines31/marketingskills",
    "graphify": "safishamsi/graphify",
    "speckit-specify": "github/spec-kit",
    "mem-search": "thedotmack/claude-mem",
    "open-design-critique": "nexu-io/open-design",
    "understand-explain": "KnowifyLab/Understand-Anything",
    "hindsight-memory": "hindsightai/hindsight",
    "bmad-brainstorming": "bmad-code-org/BMAD-METHOD",
}
HOST_RE = re.compile(r"CLAUDE_SKILL_DIR|~/\.claude|CLAUDE_PLUGIN_ROOT|hooks:\s*\n\s+-")

def test_batch2_twelve_houses_landed_docs_only():
    notice = (ROOT / "skills/NOTICE.md").read_text(encoding="utf-8")
    zh = json.loads((ROOT / "scripts/skill-catalog-zh.json").read_text(encoding="utf-8"))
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

def test_impeccable_archify_already_landed():
    for name in ("impeccable", "archify"):
        assert (ROOT / "skills" / name / "SKILL.md").is_file(), name
