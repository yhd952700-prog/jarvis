"""Workflow cluster44 guard: SDK lint steps must not pass on zero files.

The php/ruby SDK compile checks (cluster35) ran
``find src -name '*.php' -print0 | xargs -0 -n1 php -l`` (ruby twin).
The default run shell has no pipefail, so a missing/renamed source
directory made ``find`` fail into a pipe whose exit status came from
xargs; and GNU xargs without ``-r`` runs the checker once with zero
file arguments on empty input (``ruby -c`` then lints empty stdin:
Syntax OK). Net effect, proven with a stand-in checker: source tree
gone, step still rc 0 -- a blocking compile gate that goes green
precisely when there is nothing left to compile.

The steps now write the find output to a file (find's own rc gates
the step), assert the list is non-empty, and feed xargs from it.
This guard pins that shape and bans the find|xargs pipe form in
every workflow run block.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"

_SDK_LINT = {
    "php-sdk-check": ("sdk/php/jarvis-sdk/src", "*.php", "php -l"),
    "ruby-sdk-check": ("sdk/ruby/jarvis-sdk/lib", "*.rb", "ruby -c"),
}


def _run_blocks():
    for path in sorted(WORKFLOWS.glob("*.yml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        for job_name, job in (data.get("jobs") or {}).items():
            for step in (job or {}).get("steps") or []:
                if isinstance(step, dict) and step.get("run"):
                    yield path.name, job_name, step


def test_no_find_pipe_xargs_in_any_workflow():
    offenders = []
    for workflow, job_name, step in _run_blocks():
        for line in str(step["run"]).splitlines():
            if line.strip().startswith("#"):
                continue
            if re.search(r"\bfind\b.*\|\s*xargs\b", line):
                offenders.append((workflow, job_name, line.strip()))
    assert not offenders, (
        offenders,
        "find|xargs without pipefail masks a missing source tree "
        "and xargs runs the checker once on zero files: false green")


def test_sdk_lint_steps_fail_on_zero_files():
    data = yaml.safe_load(
        (WORKFLOWS / "supply-chain-audit.yml").read_text(encoding="utf-8"))
    jobs = data.get("jobs") or {}
    for job_name, (src_dir, pattern, checker) in _SDK_LINT.items():
        assert job_name in jobs, (job_name, "SDK check job deleted")
        runs = "\n".join(
            str(step.get("run") or "")
            for step in jobs[job_name].get("steps") or [])
        assert checker in runs, (job_name, checker, "checker gone")
        # The file list must be materialised and asserted non-empty
        # before the checker runs; an empty list is a red gate.
        assert "test -s" in runs, (
            job_name, "no non-empty file-list assertion: zero source "
            "files would lint nothing and report green")
        # The sources the gate claims to compile must exist today,
        # so the assertion above cannot be satisfied vacuously.
        found = list((ROOT / src_dir).rglob(pattern))
        assert found, (job_name, src_dir, pattern, "no source files")
