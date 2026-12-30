"""Eight hot skill houses, one landed skill each (2026-12-30).

Hughes approved installing Matt Pocock / Superpowers / ECC / Karpathy /
Ponytail / gstack / Addy Osmani / Anthropic skills. This batch lands one
non-duplicate skill per house into the sole authority skills/*/SKILL.md:
docs only, scripts/hooks/host references stripped, 8000-char budget,
registered in skills/NOTICE.md, Chinese catalog copy present.
Karpathy has no licence: karpathy-guidelines is self-written from the
four principles, no upstream text.
"""
from __future__ import annotations
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANDED = {
    "to-tickets": "mattpocock/skills",
    "executing-plans": "obra/superpowers",
    "agent-sort": "affaan-m/ECC",
    "karpathy-guidelines": "self-written",
    "ponytail-help": "DietrichGebert/ponytail",
    "careful": "garrytan/gstack",
    "security-and-hardening": "addyosmani/agent-skills",
    "internal-comms": "anthropics/skills",
}
HOST_RE = re.compile(r"CLAUDE_SKILL_DIR|~/\.claude|check-careful|careful-session|gstack-config|hooks:")

def test_eight_houses_landed_docs_only():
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

def test_no_duplicate_tdd_teach_authority():
    # Matt tdd/teach stay the single authority; no second copy landed here.
    assert (ROOT / "skills/tdd/SKILL.md").is_file()
    assert not (ROOT / "skills/test-driven-development").exists()
