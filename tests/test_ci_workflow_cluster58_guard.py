"""Workflow cluster58 guard: every job that runs the gateway, the
dual-engine sidecar or Node itself must really install the pinned
Node, not merely assert a version.

The sidecar declares engines >=24.24.0 <25 (.nvmrc / packaging
manifest single authority); the GitHub runner default Node is 22.x,
which kills the sidecar on gateway boot. a37 added setup-node to
deployed-stack observability-loop after that exact miss. Census of
all 18 workflows / 51 jobs found four more jobs running the gateway
or Node with no setup-node at all:

  * first-run-e2e/first-run -- verify_first_run_e2e.py boots
    `python -m src.gateway` on the runner host;
  * deployed-stack-verification/deployed-product-closure -- compose
    gateway + Playwright;
  * ci/build -- verify_image_build.py boots the gateway image;
  * ci-cd/build -- docker build-push of the gateway image.

16 jobs already installed 24.24.0; 10 of those setup-node steps
still left package-manager-cache at its default (cache on), unlike
the publishing-surface steps hardened earlier. All 20 setup-node
steps now pin node-version 24.24.0 (== .nvmrc) with
package-manager-cache: false.

Rule pinned here: a job whose step text runs node/npm/npx/uvicorn/
pytest/playwright, the gateway module, docker compose, the image
build-push action, or one of the gateway-booting verify scripts
must contain a setup-node step; and every setup-node step in every
workflow must pin the .nvmrc version with the package-manager cache
off. Census floors keep the scan from shrinking into a false green.
Public-CI `node -v` evidence is owed by the exit line; this guard
pins the wiring, not the runner result.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"

NODE_RUNNING = re.compile(
    r"\b(node|npm|npx|uvicorn|pytest|playwright)\b"
    r"|src\.gateway|docker compose|build-push-action"
    r"|verify_first_run_e2e|verify_deployed_product_closure"
    r"|verify_image_build"
    # bench_audit_append reaches the sidecar through AuditStore ->
    # sqlite_no_mmap judgement; ci/lint ran it with no setup-node
    # and runner Node 22 killed the sidecar (CI 53184780013).
    r"|bench_audit_append"
)


def _jobs():
    files = sorted(WORKFLOWS.glob("*.yml"))
    assert len(files) >= 18, f"workflow census shrank: {len(files)}"
    jobs = []
    for wf in files:
        data = yaml.safe_load(wf.read_text(encoding="utf-8")) or {}
        for job_name, job in (data.get("jobs") or {}).items():
            jobs.append((wf.name, job_name, (job or {}).get("steps") or []))
    assert len(jobs) >= 51, f"job census shrank: {len(jobs)}"
    return jobs


def _setup_node_steps(steps):
    return [s for s in steps if "setup-node" in str(s.get("uses") or "")]


def test_gateway_node_jobs_install_pinned_node():
    missing = []
    for wf_name, job_name, steps in _jobs():
        text = " ".join(
            str(s.get("run") or "") + " " + str(s.get("uses") or "")
            for s in steps
        )
        if NODE_RUNNING.search(text) and not _setup_node_steps(steps):
            missing.append(f"{wf_name}:{job_name}")
    assert not missing, f"gateway/node jobs without setup-node: {missing}"


def test_every_setup_node_pins_nvmrc_and_no_cache():
    pin = (ROOT / ".nvmrc").read_text(encoding="utf-8").strip()
    assert pin == "24.24.0", f".nvmrc drifted from sidecar engines: {pin}"
    count = 0
    for wf_name, job_name, steps in _jobs():
        for step in _setup_node_steps(steps):
            count += 1
            with_block = step.get("with") or {}
            assert str(with_block.get("node-version")) == pin, (
                f"{wf_name}:{job_name} node-version "
                f"{with_block.get('node-version')!r} != .nvmrc {pin}"
            )
            assert with_block.get("package-manager-cache") is False, (
                f"{wf_name}:{job_name} package-manager-cache not off"
            )
    assert count >= 20, f"setup-node census shrank: {count}"
