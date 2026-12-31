"""frontend-gates-fix14: every frontend_gates subcommand runs in CI.

scripts/frontend_gates.py ships three subcommands (budget, visual,
self-test) but the frontend-gates CI job only ran budget + visual.
self-test is the anti-fake-green check for the pixel differ itself:
if diff_pair ever regressed to always reporting ratio 0, the visual
gate would pass every screenshot and nothing would notice. Pin that
every subcommand the script declares is invoked by the CI job, so a
new gate command cannot land unwired.
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _subcommands() -> list[str]:
    src = (ROOT / "scripts/frontend_gates.py").read_text(encoding="utf-8")
    return re.findall(r'sub\.add_parser\("([^"]+)"', src)


def _frontend_gates_job() -> str:
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    start = ci.index("\n  frontend-gates:")
    rest = ci[start + 1:]
    nxt = re.search(r"\n  [a-z][a-z0-9-]*:\n", rest)
    return rest[:nxt.start()] if nxt else rest


def test_every_frontend_gates_subcommand_runs_in_ci():
    commands = _subcommands()
    assert {"budget", "visual", "self-test"} <= set(commands), commands
    job = _frontend_gates_job()
    for cmd in commands:
        assert f"scripts/frontend_gates.py {cmd}" in job, (
            f"frontend_gates subcommand {cmd!r} never runs in the "
            "frontend-gates CI job")
