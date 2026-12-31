"""Eight hot skill houses, batch 3 bulk landing (2026-12-30).

Hughes approved installing all eight houses; batch 3 lands the next bulk
set into sole authority skills/*/SKILL.md: docs only, scripts/hooks/host
references stripped, 8000-char budget, registered in skills/NOTICE.md,
Chinese catalog copy present. No-license doc-coauthoring/template and
duplicate test-driven-development are NOT landed.
"""
from __future__ import annotations
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANDED = {'ask-matt': 'mattpocock/skills', 'claude-handoff': 'mattpocock/skills', 'git-guardrails-claude-code': 'mattpocock/skills', 'perfect-docs': 'mattpocock/skills', 'setup-matt-pocock-skills': 'mattpocock/skills', 'setup-ts-deep-modules': 'mattpocock/skills', 'software-factory': 'mattpocock/skills', 'wayfinder': 'mattpocock/skills', 'wizard': 'mattpocock/skills', 'browser-testing-with-devtools': 'addyosmani/agent-skills', 'code-review-and-quality': 'addyosmani/agent-skills', 'frontend-ui-engineering': 'addyosmani/agent-skills', 'git-workflow-and-versioning': 'addyosmani/agent-skills', 'spec-driven-development': 'addyosmani/agent-skills', 'using-agent-skills': 'addyosmani/agent-skills', 'academy-guide': 'anthropics/skills', 'algorithmic-art': 'anthropics/skills', 'brand-guidelines': 'anthropics/skills', 'claude-api': 'anthropics/skills', 'slack-gif-creator': 'anthropics/skills', 'agentic-os': 'affaan-m/ECC', 'autonomous-agent-harness': 'affaan-m/ECC', 'autonomous-loops': 'affaan-m/ECC', 'connections-optimizer': 'affaan-m/ECC', 'continuous-learning': 'affaan-m/ECC', 'data-scraper-agent': 'affaan-m/ECC', 'ecc-conventions': 'affaan-m/ECC', 'ecc-guide': 'affaan-m/ECC', 'ecc-recipes': 'affaan-m/ECC', 'exa-search': 'affaan-m/ECC', 'fal-ai-media': 'affaan-m/ECC', 'gateguard': 'affaan-m/ECC', 'hookify-rules': 'affaan-m/ECC', 'investor-outreach': 'affaan-m/ECC', 'lead-intelligence': 'affaan-m/ECC', 'messages-ops': 'affaan-m/ECC', 'plan-orchestrate': 'affaan-m/ECC', 'social-publisher': 'affaan-m/ECC', 'story-lifecycle': 'affaan-m/ECC', 'video-editing': 'affaan-m/ECC', 'x-api': 'affaan-m/ECC', 'autoplan': 'garrytan/gstack', 'context-restore': 'garrytan/gstack', 'design-consultation': 'garrytan/gstack', 'design-html': 'garrytan/gstack', 'design-shotgun': 'garrytan/gstack', 'diagram': 'garrytan/gstack', 'document-generate': 'garrytan/gstack', 'eval-plan': 'garrytan/gstack', 'freeze': 'garrytan/gstack', 'office-hours': 'garrytan/gstack', 'plan-ceo-review': 'garrytan/gstack', 'plan-design-review': 'garrytan/gstack', 'plan-eng-review': 'garrytan/gstack', 'review': 'garrytan/gstack', 'ship': 'garrytan/gstack', 'spec': 'garrytan/gstack'}
HOST_RE = re.compile(r"CLAUDE_SKILL_DIR|~/\.claude|\.claude/|gstack-config|check-careful|careful-session|^hooks:", re.M)

def test_batch3_landed_docs_only():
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

def test_no_duplicate_or_unlicensed():
    assert (ROOT / "skills/tdd/SKILL.md").is_file() if (ROOT / "skills/tdd").exists() else True
    assert not (ROOT / "skills/test-driven-development").exists()
    assert not (ROOT / "skills/doc-coauthoring").exists()
