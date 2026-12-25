"""Patch-overlap review A (2026-12-25): 102-surface recount evidence +
console-src present-only dead-branch cleanup.

console/ + console-src/ were atomically deleted 2026-12-24
(335fdc389) and resurrection is pinned by test_old_console_removed.
Repo-source gates that still carry "check the old tree if present"
branches are therefore dead code: the branch can only fire on a tree
the removal guard forbids. This guard pins their removal while the
ui2 (sole frontend authority) checks stay fail-closed.

Load-bearing compatibility that must NOT be deleted here:
- scripts/ops/audit_console_readability.py legacy_console_present
  (audits an installed/remote old package, not the repo tree);
- freeze_checks check_frontend_payload old-console payload branch
  (rejects/verifies a stray old console inside a built payload);
- diagnostics/repair present-only old-install reporting (B19 C).
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DEAD_BRANCH_SCRIPTS = (
    "scripts/a11y_contrast.py",
    "scripts/i18n_coverage.py",
    "scripts/check_docs_ui_terms.py",
    "scripts/release/freeze_checks.py",
)


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _git_show(rel: str) -> str:
    return subprocess.run(
        ["git", "show", f"HEAD:{rel}"], cwd=ROOT,
        capture_output=True, text=True, check=True).stdout


def test_102_recount_holds_at_head():
    doc = (ROOT / "docs/GOVERNANCE-102-SURFACE-RECOUNT-20261221.md"
           ).read_text("utf-8")
    rows = re.findall(r"^\| (B\d\d) \| ([ABC]) \|", doc, re.M)
    assert len(rows) == 13 and len({r[0] for r in rows}) == 13
    moves = {cls: sum(1 for _, c in rows if c == cls) for cls in "ABC"}
    assert (55 + moves["A"], moves["B"], 34 + moves["C"]) == (57, 1, 44)
    assert [s for s, c in rows if c == "B"] == ["B15"]
    # B19/B20: both old trees really are gone at HEAD.
    listing = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "HEAD",
         "--", "console", "console-src"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert listing.strip() == ""
    # B15 + B09 guarded: formal package honestly not built.
    for rel in ("packaging/activepieces-manifest.json",
                "packaging/restic-manifest.json"):
        manifest = json.loads(_git_show(rel))
        assert manifest["bundling"]["formal_package_built"] is False, rel


def test_repo_source_gates_have_no_console_src_dead_branch():
    for rel in DEAD_BRANCH_SCRIPTS:
        text = (ROOT / rel).read_text("utf-8")
        assert "console-src" not in text, rel
    # Load-bearing old-package compatibility stays.
    audit = (ROOT / "scripts/ops/audit_console_readability.py"
             ).read_text("utf-8")
    assert "def legacy_console_present(" in audit
    freeze = (ROOT / "scripts/release/freeze_checks.py").read_text("utf-8")
    assert "def check_frontend_payload(" in freeze


def test_a11y_sources_are_ui2_only_required():
    a11y = _load("a11y_contrast_patchA", "scripts/a11y_contrast.py")
    assert {s[0] for s in a11y.SOURCES} == {"ui2", "ui2dark"}
    assert all(s[3] for s in a11y.SOURCES)  # every surface required
    assert all(p[0].startswith(("ui2:", "ui2dark:"))
               for p in a11y.PAIRS)


def test_i18n_has_no_legacy_console_surface():
    cov = _load("i18n_coverage_patchA", "scripts/i18n_coverage.py")
    assert not hasattr(cov, "CORE_FILES")
    assert not hasattr(cov, "DYNAMIC_PATTERNS")


def test_docs_ui_terms_drift_registry_current(tmp_path):
    gate = _load("check_docs_ui_terms_patchA",
                 "scripts/check_docs_ui_terms.py")
    # 2026-12-25 doc-drift round synced the four legacy-only terms
    # （我的员工/恢复码/下载恢复材料/成员与权限）: user docs now teach
    # the real ui2 entries and the registry is empty; the old page /
    # button names are banned phrases instead (honest-absence lines
    # allowed), so the drift cannot silently return.
    assert gate.LEGACY_ONLY_UI_TERMS == frozenset()
    assert len(gate.REQUIRED_UI_TERMS) == 10
    for phrase in ("我的员工", "下载恢复材料", "成员与权限", "恢复码页"):
        assert phrase in gate.BANNED_TERMS, phrase
        assert gate.BANNED_TERMS[phrase]["allow_line_contains"]

    def build(base: Path, terms) -> Path:
        target = base / "ui2-clean" / "index.html"
        target.parent.mkdir(parents=True)
        target.write_text(" ".join(terms), encoding="utf-8")
        return base

    full = build(tmp_path / "full", gate.REQUIRED_UI_TERMS)
    failures, union = gate.ui_term_failures(full)
    assert failures == [], failures
    assert all(t in union for t in gate.REQUIRED_UI_TERMS)
    # A required term missing from the ui2 author source is reported,
    # never silently waived.
    missing = build(tmp_path / "missing", gate.REQUIRED_UI_TERMS[1:])
    failures, _ = gate.ui_term_failures(missing)
    assert len(failures) == 1, failures
    assert gate.REQUIRED_UI_TERMS[0] in failures[0]
    # Drift-registry mechanism stays live for future drift.
    gate.LEGACY_ONLY_UI_TERMS = frozenset({gate.REQUIRED_UI_TERMS[0]})
    failures, _ = gate.ui_term_failures(full)
    assert len(failures) == 1 and "登记过期" in failures[0], failures
    failures, _ = gate.ui_term_failures(missing)
    assert len(failures) == 1 and "文档词表须同步" in failures[0], failures
