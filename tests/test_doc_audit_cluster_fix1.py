"""Doc-audit cluster: command checker must scan root outward docs.

doc-lint.yml triggers on every root project-face markdown and
lint_audit_claims OUTWARD_SURFACE_FILES names all 12, but
check_docs_commands USER_DOC_FILES named only README.md -- a stale
command in TUTORIAL/RELEASE-RUNBOOK/etc. passed CI unscanned
(false green surface, Hughes 2026-12-30 backlog order).
"""
import importlib.util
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


def test_command_checker_covers_outward_surface_files():
    checker = _load("check_docs_commands")
    audit = _load("lint_audit_claims")
    targets, _ = checker.doc_targets()
    scanned = {p.relative_to(ROOT).as_posix() for p in targets}
    missing = [f for f in audit.OUTWARD_SURFACE_FILES
               if f not in scanned]
    assert missing == []
