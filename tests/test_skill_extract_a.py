"""A-grade extracted skills: inspect channel + extraction discipline.

Each skill under skills/ with source_tier=third_party (2026-12-20 audit
batch plus the 2026-12-21 obra/superpowers batch) must parse through
the existing inspect channel, carry no scripts
or host references, stay inside the 8000-char injection budget, and be
registered in skills/NOTICE.md with a pinned upstream commit.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

EXTRACTED = {
    "ponytail": "MIT",
    "ponytail-review": "MIT",
    "ponytail-audit": "MIT",
    "grilling": "MIT",
    "tdd": "MIT",
    "code-review": "MIT",
    "diagnosing-bugs": "MIT",
    "codebase-design": "MIT",
    "verification-loop": "MIT",
    "skill-security-audit": "CC0-1.0",
    "ponytail-debt": "MIT",
    "domain-modeling": "MIT",
    "writing-for-agents": "MIT",
    "handoff": "MIT",
    "improve-codebase-architecture": "MIT",
    "research": "MIT",
    "taste-copywriting": "MIT",
    "accessibility": "MIT",
    "agent-security-hardening": "MIT",
    "change-impact": "MIT",
    "dispatching-parallel-agents": "MIT",
    "receiving-code-review": "MIT",
    "finishing-a-development-branch": "MIT",
}

SUPERPOWERS = {
    "dispatching-parallel-agents",
    "receiving-code-review",
    "finishing-a-development-branch",
}

HOST_REFS = re.compile(
    r"/setup-matt-pocock|scripts/[\w.-]+\.sh|PostToolUse|argument-hint|"
    r"disable-model-invocation|~/\.claude|throng|mise --|cdn\.|Mermaid|"
    r"human partner|using-superpowers|\.superpowers/|Claude Code|Codex"
)


@pytest.mark.parametrize("name,license_", sorted(EXTRACTED.items()))
def test_extracted_skill_inspects_clean(name, license_):
    from src.gateway.skill_packages import inspect_path

    summary = inspect_path(str(SKILLS_DIR / name))
    assert summary["name"] == name
    assert summary["license"] == license_
    assert summary["source_tier"] == "third_party"
    assert summary["entrypoints"] == []
    assert summary["permissions"]["allowed_tools"] == []
    assert summary["permissions"]["capabilities"] == []


@pytest.mark.parametrize("name", sorted(EXTRACTED))
def test_extracted_skill_md_only_within_budget(name):
    pkg = SKILLS_DIR / name
    files = [p for p in pkg.rglob("*") if p.is_file()]
    assert files, name
    assert all(p.suffix == ".md" for p in files), files
    text = (pkg / "SKILL.md").read_text(encoding="utf-8")
    assert len(text) <= 8000, (name, len(text))
    assert not HOST_REFS.search(text), name
    if name in SUPERPOWERS:  # 2026-12-21 batch: references scanned too
        for ref in files:
            assert not HOST_REFS.search(ref.read_text(encoding="utf-8")), ref
    # Pinned provenance in frontmatter.
    assert re.search(r"upstream_commit: [0-9a-f]{40}", text), name


def test_notice_registers_every_extracted_skill():
    notice = (SKILLS_DIR / "NOTICE.md").read_text(encoding="utf-8")
    for name in EXTRACTED:
        assert f"| {name} |" in notice, name
    assert notice.count("MIT ©") >= 22
    assert "CC0-1.0" in notice
