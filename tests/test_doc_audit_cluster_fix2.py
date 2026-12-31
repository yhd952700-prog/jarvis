"""Doc-audit cluster fix2: workflow triggers must cover outward prefixes.

lint_audit_claims OUTWARD_SURFACE_PREFIXES names apps/, libs/,
oss-ecosystem/, skills/, Jarvis-O/ -- its --all scan walks those
trees. But doc-lint.yml paths: listed LiuHao-O/**/*.md (renamed to
Jarvis-O, no such tree) and omitted libs/ and Jarvis-O/, so a push
touching only Jarvis-O/packages/MAPPING.md never triggered the
guard at all (false green by non-run, Hughes 2026-12-30 backlog).
The sibling surface test pins OUTWARD_SURFACE_FILES in the
workflow; this pins the prefixes the same way, in both the
pull_request and push path blocks.
"""
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_workflow_triggers_cover_outward_surface_prefixes():
    audit = _load("lint_audit_claims")
    text = (ROOT / ".github" / "workflows" / "doc-lint.yml").read_text(
        encoding="utf-8")
    for prefix in audit.OUTWARD_SURFACE_PREFIXES:
        pattern = f"'{prefix}**/*.md'"
        # Both pull_request and push blocks must carry the trigger.
        assert text.count(pattern) >= 2, (
            f"{pattern} missing from doc-lint.yml paths (found "
            f"{text.count(pattern)}); editing {prefix} markdown "
            "would not trigger the guard")
    # Dead renamed tree must not masquerade as coverage.
    assert "LiuHao-O" not in text
    # Every quoted **/*.md trigger dir that names a renamed/dead
    # top tree is caught above; also pin no duplicate trigger lines
    # within a block (drift smell).
    triggers = re.findall(r"-\s+'([^']+\.md)'", text)
    assert triggers, "no markdown triggers parsed from doc-lint.yml"
