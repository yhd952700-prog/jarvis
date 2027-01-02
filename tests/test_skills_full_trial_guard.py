"""Full-trial guard (Hughes 2026-12-27): every bundled skill loads.

All 602 skills/*/SKILL.md: frontmatter name matches directory,
description present, Chinese copy registered, body substantive, and
no dead relative .md references (44 skills had upstream cross-refs
to files stripped at extraction; fixed same round).
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _dead_refs(skill_dir, body):
    refs = set(re.findall(r"\]\(([^)\s]+)\)", body))
    refs |= set(re.findall(
        r"`((?:references|templates|assets|rules|reference)/[^`\s]+)`",
        body))
    dead = []
    for ref in refs:
        if not ref.endswith(".md"):
            continue
        if ref.startswith(("http", "/", "#")) or "<" in ref or "*" in ref:
            continue
        if "path/to" in ref or "%20" in ref:
            continue
        if re.match(r"\d{4}-", pathlib.Path(ref).name):
            continue
        if not (skill_dir / ref).exists() and not (ROOT / ref).exists():
            dead.append(ref)
    return sorted(dead)


def test_all_skills_load_and_refs_resolve():
    zh = json.loads(
        (ROOT / "scripts/skill-catalog-zh.json").read_text(encoding="utf-8"))
    # __pycache__ appears when earlier tests import from skills/;
    # it is bytecode residue, not a bundled skill (shard10 red
    # run 53325000508: skills/__pycache__/SKILL.md not found).
    dirs = sorted(p for p in (ROOT / "skills").iterdir()
                  if p.is_dir() and p.name != "__pycache__")
    # Public snapshot deliberately excludes the trade skill trio
    # (see tests/test_trade_skills.py snapshot skip): 602 in-tree,
    # 599 in snapshot shape. Partial presence still fails honestly.
    snapshot_excluded = {"trade-social", "trade-sourcing", "trade-website"}
    if snapshot_excluded.isdisjoint(d.name for d in dirs):
        assert len(dirs) >= 602 - len(snapshot_excluded)
    else:
        assert len(dirs) >= 602
    # other-a42: dead refs in third-party originals are frozen
    # stock (ratchet baseline, shrink-only); new dead refs and
    # stale baseline lines both fail. Upstream text untouched.
    baseline = set()
    for line in (ROOT / "scripts" / "skill_dead_ref_baseline.txt"
                 ).read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            skill, _, ref = line.partition("\t")
            baseline.add((skill, ref))
    seen_dead = set()
    dir_names = {d.name for d in dirs}
    problems = []
    for d in dirs:
        text = (d / "SKILL.md").read_text(encoding="utf-8", errors="replace")
        m = re.match(r"---\n(.*?)\n---", text, re.S)
        if not m:
            problems.append(f"{d.name}: no frontmatter")
            continue
        fm = dict(re.findall(r"(?m)^(name|description):\s*(.+)$", m.group(1)))
        if fm.get("name", "").strip("\"'") != d.name:
            problems.append(f"{d.name}: name mismatch {fm.get('name')}")
        if not fm.get("description"):
            problems.append(f"{d.name}: no description")
        if d.name not in zh:
            problems.append(f"{d.name}: no Chinese copy")
        body = re.sub(r"^---\n.*?\n---", "", text, count=1, flags=re.S)
        if len(body.strip()) < 200:
            # Alias skill: a short body that delegates by name to
            # an existing bundled skill (grill-me -> grilling)
            # is a pointer, not an empty skill.
            delegates = {t for t in re.findall(
                r"[`\"']([a-z0-9][a-z0-9-]*)[`\"']", body)
                if t in dir_names and t != d.name}
            if not delegates:
                problems.append(f"{d.name}: body too short")
        for ref in _dead_refs(d, body):
            seen_dead.add((d.name, ref))
            if (d.name, ref) not in baseline:
                problems.append(f"{d.name}: new dead ref {ref}")
    for skill, ref in sorted(baseline - seen_dead):
        if skill in dir_names:
            problems.append(f"{skill}: stale baseline dead ref {ref}")
    assert not problems, "\n".join(problems[:30])
