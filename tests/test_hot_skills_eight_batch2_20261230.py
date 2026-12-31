"""Eight hot skill houses, batch 2 bulk landing (2026-12-30).

Hughes approved installing all eight houses; batch 1 landed one per house.
This batch lands the next bulk set into sole authority skills/*/SKILL.md:
docs only, scripts/hooks/host references stripped, 8000-char budget,
registered in skills/NOTICE.md, Chinese catalog copy present.
Duplicate test-driven-development copies are NOT landed (Matt tdd stays
the single authority).
"""
from __future__ import annotations
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANDED = {'ea': 'mattpocock/skills', 'grill-me': 'mattpocock/skills', 'grill-with-docs': 'mattpocock/skills', 'implement': 'mattpocock/skills', 'implement-spec': 'mattpocock/skills', 'loop-me': 'mattpocock/skills', 'migrate-to-shoehorn': 'mattpocock/skills', 'pr': 'mattpocock/skills', 'scaffold-exercises': 'mattpocock/skills', 'to-questionnaire': 'mattpocock/skills', 'to-spec': 'mattpocock/skills', 'wait-what': 'mattpocock/skills', 'writing-beats': 'mattpocock/skills', 'writing-fragments': 'mattpocock/skills', 'writing-shape': 'mattpocock/skills', 'diagnosing-superpowers': 'obra/superpowers', 'subagent-driven-development': 'obra/superpowers', 'systematic-debugging': 'obra/superpowers', 'using-superpowers': 'obra/superpowers', 'writing-skills': 'obra/superpowers', 'config-gc': 'affaan-m/ECC', 'ecc-tools-cost-audit': 'affaan-m/ECC', 'frontend-a11y': 'affaan-m/ECC', 'healthcare-phi-compliance': 'affaan-m/ECC', 'hipaa-compliance': 'affaan-m/ECC', 'inherit-legacy-style': 'affaan-m/ECC', 'make-interfaces-feel-better': 'affaan-m/ECC', 'security-scan': 'affaan-m/ECC', 'skill-host-compat': 'affaan-m/ECC', 'swiftui-patterns': 'affaan-m/ECC', 'unified-memory': 'affaan-m/ECC', 'ponytail-gain': 'DietrichGebert/ponytail', 'ponytail-task-to-pr': 'DietrichGebert/ponytail', 'build-check': 'garrytan/gstack', 'ci-audit': 'garrytan/gstack', 'complexity-killer': 'garrytan/gstack', 'context-save': 'garrytan/gstack', 'deslop-shared-libs': 'garrytan/gstack', 'devex-review': 'garrytan/gstack', 'document-release': 'garrytan/gstack', 'guard': 'garrytan/gstack', 'health': 'garrytan/gstack', 'learn': 'garrytan/gstack', 'merge-queue': 'garrytan/gstack', 'modernize': 'garrytan/gstack', 'test-audit': 'garrytan/gstack', 'accessibility-engineering': 'addyosmani/agent-skills', 'api-and-interface-design': 'addyosmani/agent-skills', 'ci-cd-and-automation': 'addyosmani/agent-skills', 'context-engineering': 'addyosmani/agent-skills', 'debugging-and-error-recovery': 'addyosmani/agent-skills', 'documentation-and-adrs': 'addyosmani/agent-skills', 'planning-and-task-breakdown': 'addyosmani/agent-skills', 'source-driven-development': 'addyosmani/agent-skills', 'canvas-design': 'anthropics/skills', 'discernment-nudge': 'anthropics/skills', 'frontend-design': 'anthropics/skills', 'theme-factory': 'anthropics/skills', 'web-artifacts-builder': 'anthropics/skills'}
HOST_RE = re.compile(r"CLAUDE_SKILL_DIR|~/\.claude|\.claude/|gstack-config|check-careful|careful-session|^hooks:", re.M)

def test_batch2_landed_docs_only():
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

def test_no_duplicate_tdd_authority():
    assert (ROOT / "skills/tdd/SKILL.md").is_file()
    assert not (ROOT / "skills/test-driven-development").exists()
