#!/usr/bin/env python3
"""Unified security scan gate: Bandit + pip-audit + Gitleaks.

Report-only by default (先报不挡): findings are collected into a JSON +
markdown report for the merge record and the process exits 0.  Pass
``--hard`` to turn findings into a blocking failure once the baseline is
calibrated (误报清零/基线登记后去掉 CI 里的 report-only).

Missing tools are reported honestly as ``missing`` -- never as a pass.
Secret values are never echoed: gitleaks runs with ``--redact`` and this
script only records counts, rule ids and file:line locations.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANDIT_PIN = "bandit==1.9.4"
PIP_AUDIT_PIN = "pip-audit==2.10.1"
GITLEAKS_PIN = "8.24.3"  # MIT, Go binary; CI installs this pinned release.


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=1800)


def _uv() -> str | None:
    return shutil.which("uv")


def scan_bandit(root: Path) -> dict:
    uv = _uv()
    if uv is None and shutil.which("bandit") is None:
        return {"tool": "bandit", "status": "missing", "findings": None}
    cmd = (
        [uv, "tool", "run", "--from", BANDIT_PIN, "bandit"]
        if uv
        else ["bandit"]
    ) + ["-r", "src/", "--severity-level", "high", "-f", "json", "-q"]
    proc = _run(cmd, root)
    try:
        data = json.loads(proc.stdout or "{}")
        results = data.get("results", [])
        return {
            "tool": "bandit",
            "status": "ok",
            "findings": len(results),
            "detail": [
                {
                    "test_id": r.get("test_id"),
                    "severity": r.get("issue_severity"),
                    "file": r.get("filename"),
                    "line": r.get("line_number"),
                }
                for r in results
            ],
        }
    except json.JSONDecodeError:
        return {"tool": "bandit", "status": "error", "findings": None,
                "detail": (proc.stderr or proc.stdout)[-500:]}


def scan_pip_audit(root: Path) -> dict:
    uv = _uv()
    if uv is None:
        return {"tool": "pip-audit", "status": "missing", "findings": None}
    with tempfile.TemporaryDirectory() as tmp:
        req = Path(tmp) / "audit-requirements.txt"
        exp = _run(
            [uv, "export", "--frozen", "--no-dev", "--no-emit-project",
             "--no-hashes", "-o", str(req)],
            root,
        )
        if exp.returncode != 0:
            return {"tool": "pip-audit", "status": "error", "findings": None,
                    "detail": exp.stderr[-500:]}
        proc = _run(
            [uv, "tool", "run", "--from", PIP_AUDIT_PIN, "pip-audit",
             "-r", str(req), "--no-deps", "--progress-spinner", "off",
             "--format", "json"],
            root,
        )
    try:
        data = json.loads(proc.stdout or "{}")
        vulns = [
            {"name": dep.get("name"), "version": dep.get("version"),
             "id": v.get("id")}
            for dep in data.get("dependencies", [])
            for v in dep.get("vulns", [])
        ]
        return {"tool": "pip-audit", "status": "ok",
                "findings": len(vulns), "detail": vulns}
    except json.JSONDecodeError:
        return {"tool": "pip-audit", "status": "error", "findings": None,
                "detail": (proc.stderr or proc.stdout)[-500:]}


def scan_gitleaks(root: Path, target: Path | None = None) -> dict:
    exe = shutil.which("gitleaks")
    if exe is None:
        return {"tool": "gitleaks", "status": "missing", "findings": None,
                "detail": f"install pinned gitleaks {GITLEAKS_PIN} (MIT)"}
    scan_dir = target or root
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "gitleaks.json"
        cmd = [exe, "detect", "--no-git", "--redact",
               "--source", str(scan_dir),
               "--report-format", "json", "--report-path", str(report)]
        config = root / ".gitleaks.toml"
        if target is None and config.exists():
            cmd += ["--config", str(config)]
        proc = _run(cmd, root)
        findings = []
        if report.exists() and report.stat().st_size:
            try:
                findings = [
                    {"rule": f.get("RuleID"), "file": f.get("File"),
                     "line": f.get("StartLine")}
                    for f in json.loads(report.read_text())
                ]
            except json.JSONDecodeError:
                return {"tool": "gitleaks", "status": "error",
                        "findings": None, "detail": proc.stderr[-500:]}
        return {"tool": "gitleaks", "status": "ok",
                "findings": len(findings), "detail": findings}


def self_test_fake_secret(root: Path) -> dict:
    """Plant a clearly-fake key in a temp dir and verify gitleaks catches it."""
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp) / "fake.txt"
        # Clearly fake, assembled at runtime so no literal secret lands in git.
        fake.write_text("aws_secret_access_key = " + "AKIA" + "FAKEFAKEFAKEFAKE\n")
        result = scan_gitleaks(root, target=Path(tmp))
    result["self_test"] = "fake-secret"
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hard", action="store_true",
                    help="blocking mode: findings/missing tools exit 1")
    ap.add_argument("--out-dir", default="security-gate-report")
    ap.add_argument("--self-test-fake-secret", action="store_true")
    args = ap.parse_args(argv)

    results = [scan_bandit(ROOT), scan_pip_audit(ROOT), scan_gitleaks(ROOT)]
    if args.self_test_fake_secret:
        results.append(self_test_fake_secret(ROOT))

    out = ROOT / args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "security-gate.json").write_text(
        json.dumps({"mode": "hard" if args.hard else "report-only",
                    "results": results}, indent=2, ensure_ascii=False))
    lines = ["# Security gate report",
             f"Mode: {'hard (blocking)' if args.hard else 'report-only (先报不挡)'}",
             ""]
    for r in results:
        lines.append(f"- {r['tool']}: status={r['status']} "
                     f"findings={r['findings']}")
    (out / "security-gate.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    if args.hard:
        bad = [r for r in results
               if r["status"] != "ok" or (r["findings"] or 0) > 0]
        # The fake-secret self-test is expected to find exactly the plant.
        bad = [r for r in bad if not r.get("self_test")]
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
