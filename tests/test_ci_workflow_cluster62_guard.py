"""Workflow cluster62: cache-fed scanners + floating .NET tool jobs.

Two holes of the cluster59/60 family (a gate riding an unpinned or
cache-fed toolchain), found by census of all 18 workflows / 51 jobs:

1. ci.yml `security` runs `scripts/security_gate.py --hard`, which
   self-installs bandit/zizmor via `uv tool run --from <pin>` with no
   hashes -- but its setup-uv step omitted `enable-cache`, whose
   default is `auto` (on for push/pull_request), so the scanners
   themselves could be served from a poisoned uv cache. The ci-cd
   twin already disabled it. Rule: every job that runs the security
   gate summary must disable the uv cache.

2. whitehat devskim/applicationinspector ran `dotnet tool install`
   with no setup-dotnet at all, riding whatever .NET the runner
   image shipped; the pinned tool packages target net10.0, and
   continue-on-error would mask the break when the image moves.
   Rule: every job that installs a dotnet tool must first set up a
   pinned .NET with the NuGet cache off; the whitehat tools need
   the 10.0.x line their packages target.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"


def _jobs():
    files = sorted(WF.glob("*.yml"))
    assert len(files) >= 18, "workflow census shrank"
    for path in files:
        doc = yaml.safe_load(path.read_text())
        for name, job in (doc.get("jobs") or {}).items():
            yield path.name, name, job.get("steps") or []


def _runs(steps):
    return "\n".join(str(s.get("run") or "") for s in steps)


def _setup(steps, action):
    return [s for s in steps if action in str(s.get("uses") or "")]


def test_security_gate_jobs_disable_uv_cache():
    found = 0
    for wf, name, steps in _jobs():
        if "security_gate.py --hard" not in _runs(steps):
            continue
        found += 1
        uv = _setup(steps, "astral-sh/setup-uv")
        assert uv, f"{wf}::{name}: security gate without setup-uv"
        for step in uv:
            assert (step.get("with") or {}).get("enable-cache") is False, \
                f"{wf}::{name}: setup-uv cache feeds the scanners"
    assert found >= 2, "security-gate census shrank"


def test_dotnet_tool_jobs_pin_dotnet():
    found = 0
    for wf, name, steps in _jobs():
        if "dotnet tool install" not in _runs(steps):
            continue
        found += 1
        setup = _setup(steps, "actions/setup-dotnet")
        assert setup, f"{wf}::{name}: dotnet tool on floating runner .NET"
        for step in setup:
            with_ = step.get("with") or {}
            assert with_.get("dotnet-version"), \
                f"{wf}::{name}: setup-dotnet without a version pin"
            assert with_.get("cache") is False, \
                f"{wf}::{name}: NuGet cache on for a tool install"
        if wf == "whitehat-trigger73.yml":
            versions = [(s.get("with") or {}).get("dotnet-version")
                        for s in setup]
            assert versions == ["10.0.x"], \
                f"{wf}::{name}: pinned tools target net10.0, got {versions}"
    assert found >= 2, "dotnet-tool census shrank"
