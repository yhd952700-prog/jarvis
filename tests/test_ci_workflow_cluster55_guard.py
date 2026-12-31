"""Workflow cluster55 guard: path-filtered uv-sync workflows must
trigger on the manifest/lock that decides what gets installed.

skillspector.yml installs the scanner from the dev extra
(``uv sync --frozen --extra dev``; skillspector==2.14.0 is pinned in
pyproject.toml and resolved in uv.lock), but its push/pull_request
path filters listed only skills/**, the gate script, the baselines
and the workflow itself. A Dependabot uv PR bumping the scanner
touches exactly pyproject.toml + uv.lock, so the sweep never ran on
the new scanner version -- not on the PR, not on the merge push, and
the workflow has no schedule leg either. The new version would first
be exercised by some later unrelated skills/** change, with any
baseline breakage misattributed to that change.

Rule pinned here, for every workflow (not just skillspector): if a
job runs ``uv sync`` and the workflow has path filters, every
path-filtered trigger leg must list both pyproject.toml and uv.lock,
because those two files decide the installed toolset. Workflows
without path filters run on every push/PR and need no entry.
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
MANIFESTS = ("pyproject.toml", "uv.lock")


def _workflows() -> dict[str, dict]:
    files = sorted(WORKFLOWS.glob("*.yml"))
    assert len(files) >= 18, f"workflow census shrank: {len(files)}"
    return {
        f.name: yaml.safe_load(f.read_text(encoding="utf-8")) for f in files
    }


def _runs_uv_sync(data: dict) -> bool:
    for job in (data.get("jobs") or {}).values():
        for step in (job or {}).get("steps") or []:
            if "uv sync" in (step.get("run") or ""):
                return True
    return False


def _path_legs(data: dict) -> dict[str, list[str]]:
    on = data.get(True) or data.get("on") or {}
    legs: dict[str, list[str]] = {}
    if isinstance(on, dict):
        for event, cfg in on.items():
            if isinstance(cfg, dict) and cfg.get("paths"):
                legs[event] = list(cfg["paths"])
    return legs


def test_path_filtered_uv_sync_workflows_trigger_on_manifest_and_lock():
    offenders = []
    checked = 0
    for name, data in _workflows().items():
        legs = _path_legs(data)
        if not legs or not _runs_uv_sync(data):
            continue
        checked += 1
        for event, paths in legs.items():
            missing = [m for m in MANIFESTS if m not in paths]
            if missing:
                offenders.append(f"{name}:{event} missing {missing}")
    assert checked >= 1, "no path-filtered uv-sync workflow found (census?)"
    assert not offenders, (
        "uv-sync workflows whose path filters omit the manifest/lock "
        "that decides the installed toolset (a scanner/tool upgrade "
        f"would land unscanned): {offenders}"
    )


def test_skillspector_sweep_triggers_on_scanner_pin_files():
    data = _workflows()["skillspector.yml"]
    legs = _path_legs(data)
    assert set(legs) == {"push", "pull_request"}, legs.keys()
    for event, paths in legs.items():
        for manifest in MANIFESTS:
            assert manifest in paths, (
                f"skillspector {event} paths omit {manifest}: a "
                "skillspector version bump would not run the sweep"
            )
