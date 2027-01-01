"""Whitehat suitable-47 CI batch guard (2026-12-25).

Locks the invariants of the Dependabot / OpenSSF Scorecard / CodeQL /
govulncheck / cargo-audit integration so it cannot silently drift:

1. Dependabot covers pip, github-actions, npm (frontend, sidecar,
   sdk/javascript), gomod (go-engine, sdk/go) and cargo (sdk/rust),
   each directory really holding its manifest, grouped and PR-limited
   so it cannot flood CI.
2. The three new workflows are non-blocking baselines
   (continue-on-error on every job), every action is SHA-pinned
   (zizmor unpinned-uses baseline must not grow), permissions are
   least-privilege (top level contents:read, no write-all, the only
   write scope is security-events for SARIF upload), and none of them
   triggers on pull_request_target.
3. govulncheck / cargo-audit tool versions stay pinned, CodeQL keeps
   its language matrix (workflow cluster38 widened it past python +
   javascript-typescript to every shipped language with a none/manual
   build mode; see test_ci_workflow_cluster38_guard.py).
4. Every tool is registered in oss-registry.yaml with shipped=false
   (dev/CI only, never in the product or the installer).
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
NEW_WORKFLOWS = ("scorecard.yml", "codeql.yml", "supply-chain-audit.yml")

# (ecosystem, directory, manifest that must exist in that directory)
DEPENDABOT_COVERAGE = (
    ("uv", "/", "uv.lock"),
    ("github-actions", "/", ".github/workflows/ci.yml"),
    ("npm", "/frontend", "frontend/package.json"),
    ("npm", "/sidecar", "sidecar/package.json"),
    ("npm", "/sdk/javascript/jarvis-sdk",
     "sdk/javascript/jarvis-sdk/package.json"),
    ("gomod", "/go-engine", "go-engine/go.mod"),
    ("gomod", "/sdk/go/jarvis", "sdk/go/jarvis/go.mod"),
    ("cargo", "/sdk/rust/jarvis-sdk", "sdk/rust/jarvis-sdk/Cargo.toml"),
)

REGISTRY_NAMES = (
    "openssf-scorecard",
    "codeql",
    "govulncheck",
    "cargo-audit",
    "dependabot",
)

SHA_PIN = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def _load(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path} must parse to a mapping"
    return data


def _triggers(workflow: dict) -> dict:
    # YAML 1.1 parses the bare key `on` as boolean True.
    triggers = workflow.get("on", workflow.get(True))
    assert isinstance(triggers, dict), "workflow triggers must be a mapping"
    return triggers


def test_dependabot_coverage_grouping_and_limits():
    config = _load(ROOT / ".github" / "dependabot.yml")
    assert config.get("version") == 2
    updates = config.get("updates") or []
    seen = {(u.get("package-ecosystem"), u.get("directory")) for u in updates}
    for ecosystem, directory, manifest in DEPENDABOT_COVERAGE:
        assert (ecosystem, directory) in seen, (
            f"dependabot missing {ecosystem} {directory}")
        assert (ROOT / manifest).exists(), (
            f"dependabot directory {directory} has no {manifest}")
    for update in updates:
        assert update.get("schedule", {}).get("interval") == "weekly", update
        limit = update.get("open-pull-requests-limit")
        assert isinstance(limit, int) and 1 <= limit <= 5, update
        assert update.get("groups"), f"ungrouped dependabot entry: {update}"


def test_new_workflows_non_blocking_sha_pinned_least_privilege():
    for name in NEW_WORKFLOWS:
        workflow = _load(WORKFLOWS / name)
        triggers = _triggers(workflow)
        assert "pull_request_target" not in triggers, name
        assert "schedule" in triggers and "workflow_dispatch" in triggers, name
        assert workflow.get("permissions") == {"contents": "read"}, name
        jobs = workflow.get("jobs") or {}
        assert jobs, name
        for job_name, job in jobs.items():
            if name == "supply-chain-audit.yml" and (
                        job_name == "cargo-check"
                        or job_name.endswith("-sdk-check")):
                # Compile check, not a findings baseline: gates for
                # real (workflow header); a32 aligned this guard.
                assert job.get("continue-on-error") is not True
            else:
                assert job.get("continue-on-error") is True, (
                    f"{name}:{job_name} must stay non-blocking until "
                    "its baseline is triaged")
            for scope, level in (job.get("permissions") or {}).items():
                assert level in ("read", "write"), (name, job_name, scope)
                if level == "write":
                    assert scope == "security-events", (
                        f"{name}:{job_name} write scope {scope} is not "
                        "least-privilege")
            for step in job.get("steps") or []:
                uses = step.get("uses")
                if uses:
                    assert SHA_PIN.match(uses), (
                        f"{name}:{job_name} unpinned action {uses!r}; "
                        "SHA-pin it (zizmor unpinned-uses baseline)")


def test_tool_versions_pinned_and_codeql_languages():
    supply = (WORKFLOWS / "supply-chain-audit.yml").read_text(encoding="utf-8")
    assert "golang.org/x/vuln/cmd/govulncheck@v1.1.4" in supply
    assert "cargo-audit@0.21.0" in supply
    # No committed Cargo.lock today: the job must generate one before
    # auditing, or cargo audit has nothing to audit.
    assert "cargo generate-lockfile" in supply
    codeql = _load(WORKFLOWS / "codeql.yml")
    include = codeql["jobs"]["analyze"]["strategy"]["matrix"]["include"]
    languages = {entry["language"] for entry in include}
    assert languages == {
        "actions", "python", "javascript-typescript", "ruby", "csharp",
        "java-kotlin", "rust", "go",
    }
    scorecard = (WORKFLOWS / "scorecard.yml").read_text(encoding="utf-8")
    assert "publish_results: false" in scorecard


def test_rust_sdk_cargo_check_job_and_native_tls_pin():
    """2026-12-25: sdk/rust had cargo-audit but no CI job ever compiled
    it, and reqwest's TLS backend rode on defaults (0.13 flipped
    default-tls native-tls -> rustls). Lock both: a cargo-check job
    (blocking compile gate unlike its baseline siblings, path-triggered on
    sdk/rust) and the explicit native-tls feature in Cargo.toml."""
    workflow = _load(WORKFLOWS / "supply-chain-audit.yml")
    job = (workflow.get("jobs") or {}).get("cargo-check")
    assert job, "supply-chain-audit.yml lost its cargo-check job"
    assert job.get("continue-on-error") is not True  # blocking compile gate
    runs = " ".join(
        str(step.get("run") or "") for step in job.get("steps") or [])
    assert "cargo check --all-targets" in runs
    paths = _triggers(workflow)["pull_request"]["paths"]
    assert "sdk/rust/**" in paths
    cargo_toml = (ROOT / "sdk/rust/jarvis-sdk/Cargo.toml").read_text(
        encoding="utf-8")
    reqwest = next(
        line for line in cargo_toml.splitlines()
        if line.startswith("reqwest ="))
    assert '"native-tls"' in reqwest, (
        "reqwest TLS backend must stay explicitly native-tls; "
        "defaults silently switch to rustls at reqwest 0.13")
    assert "rustls" not in reqwest


def test_registry_entries_shipped_false():
    registry = _load(ROOT / "oss-registry.yaml")
    entries = {}
    for section in ("components", "non_python_components"):
        for comp in registry.get(section) or []:
            entries[comp.get("name")] = comp
    for name in REGISTRY_NAMES:
        assert name in entries, f"{name} not registered in oss-registry.yaml"
        assert entries[name].get("shipped") is False, (
            f"{name} is dev/CI only and must stay shipped=false")
        assert entries[name].get("license"), name
        assert entries[name].get("source"), name


def test_dependabot_major_grouped_never_ignored():
    """2026-12-25 flood root cause: minor/patch were grouped but major
    updates were not, so each major opened its own PR and ~45 queued
    CI+Dual runs blocked the main queue on Dependabot's first day.
    Every ecosystem entry must group major separately (reviewed apart
    from minor/patch) and must not ignore majors away."""
    config = _load(ROOT / ".github" / "dependabot.yml")
    for update in config.get("updates") or []:
        label = f"{update.get('package-ecosystem')} {update.get('directory')}"
        groups = update.get("groups") or {}
        covered = set()
        for group in groups.values():
            assert group.get("patterns") == ["*"], (label, group)
            covered.update(group.get("update-types") or [])
        assert {"major", "minor", "patch"} <= covered, (
            f"{label}: update-types {sorted(covered)} leave some "
            "updates ungrouped (one PR each, CI flood)")
        for ignore in update.get("ignore") or []:
            assert "major" not in str(ignore.get("update-types") or ""), (
                f"{label}: majors must be grouped for review, "
                "not ignored/dropped")


def test_ci_and_dual_push_main_only_pr_kept():
    """push+pull_request on every branch double-triggered CI and the
    dual-engine contract for every Dependabot/feature branch. Push is
    main-only; pull_request stays so branches still get exactly one
    run per workflow."""
    for name in ("ci.yml", "dual-engine-contract.yml"):
        triggers = _triggers(_load(WORKFLOWS / name))
        push = triggers.get("push") or {}
        assert push.get("branches") == ["main"], (
            f"{name}: push must be main-only, got {push.get('branches')!r}")
        assert "pull_request" in triggers, (
            f"{name}: pull_request trigger must be kept")
    dual_push = _triggers(_load(WORKFLOWS / "dual-engine-contract.yml"))["push"]
    assert dual_push.get("paths"), "dual push path filter must be kept"
