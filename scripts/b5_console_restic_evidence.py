"""B5 shard C evidence checklist: B19/B20 console ten checks + B09
restic de-guarded preconditions (2026-12-23).

Automates what can be probed from the tree (counts, reference
surfaces, manifest pins, surface parity, rollback path) and validates
external evidence files for what cannot (30-day zero-hit observation
export, old-package upgrade smoke, formal package build, Windows
real-machine restic run). Missing/stale/wrong-commit evidence stays
blocked; this script never fabricates a pass and never deletes the
old trees. Exit 0 only when both deletion and de-guarded are ready,
else exit 2 with the full JSON checklist on stdout.

Evidence file schema (JSON object):
  {"kind": "...", "commit": "<full HEAD sha>", "recorded_at": <epoch>,
   "result": "pass", "detail": "<what was actually run/observed>"}
Kinds: legacy_observation_export (also requires deletion_gate.ready,
total_hits=0, observation_persisted=true, window>=30d in the file),
old_package_upgrade_smoke, formal_package_build,
windows_real_machine_restic.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

MIN_WINDOW_S = 30 * 24 * 3600
EVIDENCE_MAX_AGE_S = {
    "legacy_observation_export": 7 * 24 * 3600,
    "old_package_upgrade_smoke": 30 * 24 * 3600,
    "formal_package_build": 30 * 24 * 3600,
    "windows_real_machine_restic": 30 * 24 * 3600,
}
RESTIC_SURFACES = (
    "packaging/stage_payload.py",
    "packaging/make_release.py",
    "packaging/verify_payload_clean.py",
    "packaging/smoke_payload.py",
    "packaging/PAYLOAD-CONTENT.md",
    "src/desktop/diagnostics.py",
    "installer/jarvis-setup.nsi",
    "installer/jarvis.iss",
    "Install-Jarvis.ps1",
    ".github/workflows/windows-installer.yml",
    "oss-registry.yaml",
    "docs/compliance/THIRD-PARTY-NOTICES.txt",
)


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, timeout=120)
    return proc.stdout if proc.returncode == 0 else ""


def _read(root: Path, rel: str) -> str:
    path = root / rel
    return path.read_text(encoding="utf-8", errors="ignore") \
        if path.is_file() else ""


def _check(cid: str, ok: bool, reasons: list, **extra) -> dict:
    return {"id": cid, "status": "pass" if ok else "blocked",
            "reasons": reasons, **extra}


def _validate_evidence(items: list, kind: str, head: str,
                       now: float) -> tuple[bool, list]:
    matched = [e for e in items if isinstance(e, dict)
               and e.get("kind") == kind]
    if not matched:
        return False, ["missing_evidence"]
    reasons: list = []
    for ev in matched:
        ev_reasons = []
        commit = str(ev.get("commit") or "")
        if not head or commit != head:
            ev_reasons.append("commit_mismatch")
        recorded = ev.get("recorded_at")
        if not isinstance(recorded, (int, float)) or \
                now - float(recorded) > EVIDENCE_MAX_AGE_S[kind] or \
                float(recorded) > now + 3600:
            ev_reasons.append("stale_or_future_evidence")
        if ev.get("result") != "pass":
            ev_reasons.append("result_not_pass")
        if not str(ev.get("detail") or "").strip():
            ev_reasons.append("detail_missing")
        if kind == "legacy_observation_export":
            gate = ev.get("deletion_gate") or {}
            if gate.get("ready") is not True:
                ev_reasons.append("deletion_gate_not_ready")
            if ev.get("total_hits") != 0:
                ev_reasons.append("total_hits_not_zero")
            if ev.get("observation_persisted") is not True:
                ev_reasons.append("observation_not_persisted")
            window = ev.get("observation_window_s")
            if not isinstance(window, (int, float)) or \
                    window < MIN_WINDOW_S:
                ev_reasons.append("observation_window_below_minimum")
        if not ev_reasons:
            return True, []
        reasons.extend(ev_reasons)
    return False, sorted(set(reasons))


def build_report(root: Path, evidence: list, now: float) -> dict:
    head = _git(root, "rev-parse", "HEAD").strip()
    tree = _git(root, "ls-tree", "-r", "--name-only", "HEAD",
                "console", "console-src").splitlines()
    console_files = sum(1 for p in tree if p.startswith("console/"))
    console_src_files = sum(
        1 for p in tree if p.startswith("console-src/"))
    ref_files = _git(
        root, "grep", "-l", "-E",
        r"console-src|console_static|console_contract|console-contract"
        r"|\"/console|console/index|console/theme|console/assets",
        "HEAD", "--", ".", ":(exclude)console", ":(exclude)console-src",
    ).splitlines()
    ref_files = [p.split(":", 1)[-1] for p in ref_files if p.strip()]
    # src inventory uses the same needle as the patch3 guard
    # (console-src|console/): broader needles false-positive on
    # console_contract module names in SBOM/notices.
    src_refs = sorted(
        p.split(":", 1)[-1] for p in _git(
            root, "grep", "-l", "-E", r"console-src|console/",
            "HEAD", "--", "src").splitlines() if p.strip())
    src_inventory = {
        "src/common/governance_authority.py", "src/desktop/__init__.py",
        "src/desktop/assets/pet/README.md", "src/desktop/diagnostics.py",
        "src/desktop/native_window.py", "src/desktop/repair.py",
        "src/gateway/console_static.py", "src/gateway/contract.py",
        "src/gateway/idle_lock.py", "src/gateway/main.py",
        "src/gateway/owner_entries.py", "src/gateway/view_as.py",
        "src/observability/boot_report.py", "src/selfupgrade/gates.py",
        "src/selfupgrade/manifest.py", "src/upgrade/backups.py",
        "src/upgrade/console_contract.py", "src/upgrade/errors.py",
        "src/upgrade/manager.py", "src/upgrade/startup_probe.py",
    }
    test_refs = sorted(p for p in ref_files if p.startswith("tests/"))
    env_refs = _git(
        root, "grep", "-l", "-E",
        "JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY", "HEAD", "--", ".",
        ":(exclude)console", ":(exclude)console-src").splitlines()
    env_refs = [p.split(":", 1)[-1] for p in env_refs if p.strip()]

    obs_ok, obs_reasons = _validate_evidence(
        evidence, "legacy_observation_export", head, now)
    old_ok, old_reasons = _validate_evidence(
        evidence, "old_package_upgrade_smoke", head, now)

    compose = _read(root, "docker-compose.prod.yml")
    console_static = _read(root, "src/gateway/console_static.py")
    config_ok = ("JARVIS_CONSOLE_DIST" not in compose
                 and "JARVIS_UI2_DIR" in compose
                 and 'return "ui2"' in console_static)
    plugin_refs = [p for p in src_refs
                   if p.startswith(("src/plugins/", "src/integrations/"))]
    egress = _read(root, "src/security/egress_registry.py")
    plugin_ok = not plugin_refs and "console-src" not in egress
    ui2_refs = [p for p in ref_files if p.startswith(
        ("ui2-clean/", "frontend/src/"))]
    dockerfile = _read(root, "Dockerfile")
    first_run = _read(root, ".github/workflows/first-run-e2e.yml")
    build_reasons = []
    if re.search(r"COPY[^\n]*\bconsole\b", dockerfile):
        build_reasons.append("dockerfile_copies_legacy_console")
    if "console-src" in first_run:
        build_reasons.append("first_run_e2e_builds_legacy_console_src")
    retirement_doc = _read(root, "docs/console-retirement-20261219.md")
    worker_ok = ("sw.js" in retirement_doc
                 and (root / "ui2-workbench" / "sw.js").is_file())
    packaging_guards = all(
        (root / rel).is_file() for rel in (
            "tests/test_console_retirement_repoint.py",
            "tests/test_patch3_console_ten.py"))
    rollback_ok = console_files > 0 and 'return "ui2"' in console_static

    ten_checks = [
        _check("dynamic_routing_observation", obs_ok, obs_reasons),
        _check("registration_reflection",
               set(src_refs) <= src_inventory,
               [f"src_ref_not_in_inventory:{p}"
                for p in src_refs if p not in src_inventory],
               src_reference_files=src_refs),
        _check("config_env", config_ok,
               [] if config_ok else ["deployment_or_rollback_env_open"],
               env_reference_file_count=len(env_refs)),
        _check("plugin_event", plugin_ok,
               [] if plugin_ok else ["plugin_or_egress_legacy_refs"],
               plugin_reference_files=plugin_refs),
        _check("css_theme", not ui2_refs,
               [] if not ui2_refs else ["ui2_references_legacy_theme"],
               ui2_reference_files=ui2_refs),
        _check("build", not build_reasons, build_reasons),
        _check("external_compat_old_package", old_ok, old_reasons),
        _check("worker_service_worker", worker_ok,
               [] if worker_ok else ["root_sw_strategy_or_ui2_sw_missing"]),
        _check("tests_packaging", packaging_guards,
               [] if packaging_guards else ["packaging_guards_missing"],
               test_reference_file_count=len(test_refs)),
        _check("rollback", rollback_ok,
               [] if rollback_ok else ["git_revert_path_unproven"],
               note="git history revert only; runtime rollback env removed"),
    ]
    console = {
        "head": head,
        "counts": {
            "console_files": console_files,
            "console_src_files": console_src_files,
            "tree_outside_reference_files": len(ref_files),
            "src_reference_files": len(src_refs),
            "test_reference_files": len(test_refs),
            "env_reference_files": len(env_refs),
        },
        "ten_checks": ten_checks,
        "deletion_ready": all(
            c["status"] == "pass" for c in ten_checks),
        "note": "old trees are not deleted by this checklist; "
                "deletion is one atomic batch after all ten pass",
    }

    manifest = {}
    try:
        manifest = json.loads(_read(root, "packaging/restic-manifest.json"))
    except ValueError:
        manifest = {}
    bundling = manifest.get("bundling") or {}
    archives = manifest.get("archives") or {}
    pins_ok = (
        manifest.get("version") == "0.20.0"
        and manifest.get("license") == "BSD-2-Clause"
        and set(archives) == {"linux_amd64", "linux_arm64",
                              "windows_amd64"}
        and all(re.fullmatch(r"[0-9a-f]{64}",
                             str(a.get("sha256") or ""))
                for a in archives.values())
        and bundling.get("payload_paths") == [
            "runtime-restic/restic.exe", "runtime-restic/LICENSE",
            "packaging/restic-manifest.json"])
    surfaces = {}
    for rel in RESTIC_SURFACES:
        surfaces[rel] = "restic" in _read(root, rel).lower()
    formal_ok, formal_reasons = _validate_evidence(
        evidence, "formal_package_build", head, now)
    win_ok, win_reasons = _validate_evidence(
        evidence, "windows_real_machine_restic", head, now)
    formal_built = bundling.get("formal_package_built") is True
    restic_checks = [
        _check("pinned_manifest_fail_closed", pins_ok,
               [] if pins_ok else ["manifest_pin_or_payload_paths_drift"]),
        _check("surface_parity", all(surfaces.values()),
               [f"surface_missing_restic:{rel}"
                for rel, ok in surfaces.items() if not ok],
               surfaces=surfaces),
        _check("formal_package_build", formal_ok and formal_built,
               formal_reasons + ([] if formal_built
                                 else ["formal_package_built_false"])),
        _check("windows_real_machine", win_ok, win_reasons),
    ]
    restic = {
        "pinned_version": manifest.get("version"),
        "formal_package_built": formal_built,
        "checks": restic_checks,
        "de_guarded_ready": all(
            c["status"] == "pass" for c in restic_checks),
        "note": "guarded until a real formal package is built and "
                "the bundled restic.exe runs on Windows",
    }
    return {"console_b19_b20": console, "restic_b09": restic}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--evidence", action="append", default=[],
                        help="external evidence JSON file (repeatable)")
    args = parser.parse_args(argv)
    evidence = []
    for rel in args.evidence:
        try:
            evidence.append(json.loads(
                Path(rel).read_text(encoding="utf-8")))
        except (OSError, ValueError):
            evidence.append({"kind": "invalid", "result": "fail"})
    report = build_report(Path(args.root), evidence, time.time())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    ready = (report["console_b19_b20"]["deletion_ready"]
             and report["restic_b09"]["de_guarded_ready"])
    return 0 if ready else 2


if __name__ == "__main__":
    sys.exit(main())
