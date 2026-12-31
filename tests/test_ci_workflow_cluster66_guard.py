"""Workflow cluster66: one npm ci ran dependency lifecycle scripts.

65 batches hardened permissions, timeouts, SHA pins, caches,
toolchains, the release builder and Maven plugin goals -- and the
supply-chain SDK job already installs with ``npm ci
--ignore-scripts`` (its comment even explains why). But the
blocking Frontend Gates job ran a bare ``npm ci`` in frontend/:
npm then executes the lifecycle scripts of the locked tree
(esbuild and fsevents postinstall in the current lockfile, 380
packages) inside a gate whose whole point is verifying the
committed bundle. A compromised or typosquatted lockfile entry
gets code execution at install time, before any build step runs.

esbuild's platform binary ships through its optional
@esbuild/<platform> package; the postinstall only validates /
falls back, so script-free install does not change the build.
fsevents is macOS-only optional. Rule: every npm install command
in a workflow run block must pass --ignore-scripts.
"""
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
NPM_INSTALL = re.compile(r"(^|\s)npm\s+(ci|install|i)(\s|$)")


def _npm_install_lines():
    files = sorted(WF.glob("*.yml"))
    assert len(files) >= 18, "workflow census shrank"
    found = []
    for path in files:
        doc = yaml.safe_load(path.read_text())
        for job_name, job in (doc.get("jobs") or {}).items():
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                run = str(step.get("run") or "")
                for line in run.splitlines():
                    stripped = line.strip()
                    if stripped.startswith("#"):
                        continue
                    if NPM_INSTALL.search(stripped):
                        found.append((path.name, job_name, stripped))
    return found


def test_every_npm_install_is_script_free():
    found = _npm_install_lines()
    assert len(found) >= 2, "npm install census shrank"
    offenders = [f for f in found if "--ignore-scripts" not in f[2]]
    assert not offenders, (
        "npm install without --ignore-scripts runs dependency "
        f"lifecycle scripts in CI: {offenders}"
    )


def test_frontend_gates_install_is_script_free():
    found = [
        line for name, job, line in _npm_install_lines()
        if name == "ci.yml" and job == "frontend-gates"
    ]
    assert found, "frontend-gates npm install step vanished"
    assert all("--ignore-scripts" in line for line in found)
