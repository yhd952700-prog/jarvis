"""other-a42 guard: two FAILED303 faces (CI 52942131630).

- redteam: _sensitivity_scan mapping-mode subclass branch was
  the same dead code, and nested subclass values were never
  pushed; evil containers hold local.
- skills: dead refs frozen in a shrink-only ratchet baseline;
  new dead refs and stale baseline lines fail, alias skills
  delegating to an existing bundled skill are not empty.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_router_evil_container_holds_local():
    from src.common.router_value import (
        sensitivity_from_mapping as sfm)

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("evil iter")

    assert sfm({"x": EvilList(
        [{"sensitivity": "confidential"}])}) is True
    assert sfm({"x": [{"sensitivity": "low"}]}) is False
    assert sfm({"sensitivity": "low"}) is False


def test_skill_dead_ref_baseline_ratchet_shape():
    baseline_path = ROOT / "scripts" / "skill_dead_ref_baseline.txt"
    lines = [line for line in baseline_path.read_text(
        encoding="utf-8").splitlines()
        if line and not line.startswith("#")]
    assert len(lines) >= 600  # frozen stock, shrink-only
    assert lines == sorted(lines)
    assert len(lines) == len(set(lines))
    for line in lines:
        skill, sep, ref = line.partition("\t")
        assert sep and skill and ref.endswith(".md"), line
    guard = (ROOT / "tests" / "test_skills_full_trial_guard.py"
             ).read_text(encoding="utf-8")
    assert "skill_dead_ref_baseline.txt" in guard
    assert "new dead ref" in guard
    assert "stale baseline" in guard
    # Alias delegation targets really exist.
    for alias in ("grill-me", "grill-with-docs"):
        body = (ROOT / "skills" / alias / "SKILL.md").read_text(
            encoding="utf-8")
        assert re.search(r"[`\"']grilling[`\"']", body), alias
    assert (ROOT / "skills" / "grilling" / "SKILL.md").exists()
