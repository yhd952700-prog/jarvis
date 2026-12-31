"""Workflow cluster56 guard: doc-lint must trigger on the code its
checkers read, not only on the docs they judge.

doc-lint.yml runs four checkers. Two of them read far beyond the
markdown surface:

- scripts/check_docs_ui_terms.py reads every src/**/*.py file
  (REQUIRED_BACKEND_TERMS is judged against BACKEND_SRC rglob) plus
  named backend diagnostic sources, on top of ui2-clean/index.html
  and frontend/src/**.
- scripts/check_docs_commands.py validates documented commands
  against the argparse definitions and script files they reference,
  which live under src/ and scripts/.

But the push/pull_request path filters listed only docs, the four
checker scripts themselves, ui2-clean/index.html and frontend/src/**.
Renaming a backend term, a CLI flag or a referenced script therefore
triggered no doc-lint run -- not on the PR, not on the merge push, and
the workflow has no schedule leg -- so the breakage surfaced only on
some later unrelated docs change, misattributed to that change
(same family as cluster55's scanner-pin trigger hole).

Rule pinned here: both doc-lint path-filtered legs must list
src/**/*.py and scripts/**/*.py, and the checker sources must still
actually read that surface (so the trigger entries cannot rot into
dead weight if the checkers stop reading code).
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
CODE_SURFACE = ("src/**/*.py", "scripts/**/*.py")


def _doc_lint_legs() -> dict[str, list[str]]:
    files = sorted(WORKFLOWS.glob("*.yml"))
    assert len(files) >= 18, f"workflow census shrank: {len(files)}"
    data = yaml.safe_load(
        (WORKFLOWS / "doc-lint.yml").read_text(encoding="utf-8"))
    on = data.get(True) or data.get("on") or {}
    legs: dict[str, list[str]] = {}
    for event, cfg in on.items():
        if isinstance(cfg, dict) and cfg.get("paths"):
            legs[event] = list(cfg["paths"])
    return legs


def test_doc_lint_triggers_on_code_its_checkers_read():
    legs = _doc_lint_legs()
    assert set(legs) == {"push", "pull_request"}, legs.keys()
    offenders = []
    for event, paths in legs.items():
        missing = [p for p in CODE_SURFACE if p not in paths]
        if missing:
            offenders.append(f"doc-lint:{event} missing {missing}")
    assert not offenders, (
        "doc-lint checkers read src/ and scripts/ but the trigger "
        "paths omit them (a backend term / CLI flag / script rename "
        f"would land unlinted): {offenders}"
    )


def test_checkers_still_read_the_code_surface():
    ui_terms = (ROOT / "scripts" / "check_docs_ui_terms.py").read_text(
        encoding="utf-8")
    assert "BACKEND_SRC" in ui_terms and 'rglob("*.py")' in ui_terms, (
        "check_docs_ui_terms.py no longer reads src/**/*.py; "
        "re-derive the doc-lint trigger surface instead of keeping "
        "stale path entries")
    commands = (ROOT / "scripts" / "check_docs_commands.py").read_text(
        encoding="utf-8")
    assert "argparse" in commands and 'glob("*.py")' in commands, (
        "check_docs_commands.py no longer reads argparse definitions "
        "from source; re-derive the doc-lint trigger surface")
