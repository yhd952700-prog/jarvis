"""Security-scan face POC (SBOM winner batch 9, Actions only).

Licence first: gitleaks MIT, trivy Apache-2.0; both are
CI/dev gate tools, not shipped, never bundled. Whole
official usage, same pins as every other surface:
gitleaks 8.30.1 official tarball sha256-verified, modern
dir/git/stdin verbs (detect/protect deprecated v8.19),
--redact always; trivy official image 0.77.0 digest pin,
fs vuln/secret + config misconfig scanners, JSON report,
--severity HIGH,CRITICAL --exit-code 1 hard gate (the
ci.yml gate form). Planted findings are clearly-fake /
known-vulnerable fixtures assembled at runtime in temp
dirs; secret values must never appear in any report.
Zero self-built deleted honestly: runtime leak_scan and
sbom_value judgement layers are product contract, not
second scanners. Production secret rotation, registry
image scanning and DB mirroring NOT_VERIFIED.
"""
from __future__ import annotations

import hashlib
import os
import json
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

GITLEAKS_VERSION = "8.30.1"
GITLEAKS_SHA256 = (
    "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb")
GITLEAKS_URL = (
    "https://github.com/gitleaks/gitleaks/releases/download/"
    f"v{GITLEAKS_VERSION}/gitleaks_{GITLEAKS_VERSION}_linux_x64.tar.gz")
TRIVY_IMAGE = "aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True,
                          timeout=900, **kw)


def check(cond, label):
    print(("PASS " if cond else "FAIL ") + label, flush=True)
    if not cond:
        raise SystemExit(f"security-scan POC failed: {label}")


def fetch_gitleaks(tmp: Path) -> Path:
    tarball = tmp / "gitleaks.tar.gz"
    urllib.request.urlretrieve(GITLEAKS_URL, tarball)
    with tarball.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    check(digest == GITLEAKS_SHA256, "gitleaks tarball sha256 pin")
    with tarfile.open(tarball) as tf:
        tf.extract("gitleaks", tmp)
    exe = tmp / "gitleaks"
    exe.chmod(0o755)
    out = run([str(exe), "version"])
    check(GITLEAKS_VERSION in out.stdout, "gitleaks version 8.30.1")
    return exe


def gitleaks_scan(exe, verb, target, report, stdin_text=None):
    cmd = [str(exe), verb, "--redact", "--no-banner",
           "--report-format", "json", "--report-path", str(report)]
    if target is not None:
        cmd.append(str(target))
    return run(cmd, input=stdin_text)


def gitleaks_poc(exe: Path, tmp: Path) -> None:
    # Clearly fake, assembled at runtime: no literal secret in git.
    fake = "AKIA" + "Q7X2MPLKDRWZAB34"
    plant = f"aws_access_key_id = {fake}\n"

    clean = tmp / "clean"
    clean.mkdir()
    (clean / "hello.txt").write_text("hello world\n")
    rep = tmp / "clean.json"
    proc = gitleaks_scan(exe, "dir", clean, rep)
    check(proc.returncode == 0, "gitleaks dir clean exit 0")

    dirty = tmp / "dirty"
    dirty.mkdir()
    (dirty / "config.txt").write_text(plant)
    rep = tmp / "dirty.json"
    proc = gitleaks_scan(exe, "dir", dirty, rep)
    findings = json.loads(rep.read_text()) if rep.exists() else []
    check(proc.returncode == 1 and len(findings) >= 1,
          "gitleaks dir planted caught exit 1")
    check(fake not in rep.read_text()
          and fake not in proc.stdout + proc.stderr,
          "gitleaks dir report redacted")

    rep = tmp / "stdin.json"
    proc = gitleaks_scan(exe, "stdin", None, rep, stdin_text=plant)
    findings = json.loads(rep.read_text()) if rep.exists() else []
    check(proc.returncode == 1 and len(findings) >= 1,
          "gitleaks stdin planted caught exit 1")
    check(fake not in rep.read_text(), "gitleaks stdin redacted")

    repo = tmp / "repo"
    repo.mkdir()
    run(["git", "init", "-q", str(repo)])
    run(["git", "-C", str(repo), "config", "user.email", "poc@example.invalid"])
    run(["git", "-C", str(repo), "config", "user.name", "poc"])
    (repo / "config.txt").write_text(plant)
    run(["git", "-C", str(repo), "add", "."])
    run(["git", "-C", str(repo), "commit", "-qm", "plant"])
    rep = tmp / "git.json"
    proc = gitleaks_scan(exe, "git", repo, rep)
    findings = json.loads(rep.read_text()) if rep.exists() else []
    check(proc.returncode == 1 and len(findings) >= 1,
          "gitleaks git history planted caught exit 1")
    check(fake not in rep.read_text(), "gitleaks git redacted")


def trivy(tmp: Path, cache: Path, fixture: Path, args):
    # Run as the runner uid: root-owned DB cache cannot be
    # cleaned up and ignore_cleanup_errors still raises on
    # chmod in 3.12 (runs 53225956335/53226630019).
    cmd = ["docker", "run", "--rm",
           "--user", f"{os.getuid()}:{os.getgid()}",
           "-e", "HOME=/tmp",
           "-v", f"{fixture}:/scan:ro",
           "-v", f"{cache}:/cache",
           TRIVY_IMAGE, "--cache-dir", "/cache"] + args
    return run(cmd)


def trivy_poc(tmp: Path) -> None:
    cache = tmp / "trivy-cache"
    cache.mkdir()
    out = run(["docker", "run", "--rm", TRIVY_IMAGE, "--version"])
    check("0.77.0" in out.stdout, "trivy version 0.77.0")

    clean = tmp / "tclean"
    clean.mkdir()
    (clean / "hello.txt").write_text("hello world\n")
    proc = trivy(tmp, cache, clean,
                 ["fs", "--scanners", "vuln,secret,misconfig",
                  "--severity", "HIGH,CRITICAL", "--exit-code", "1",
                  "--format", "json", "--quiet", "/scan"])
    check(proc.returncode == 0, "trivy fs clean exit 0")

    vuln = tmp / "tvuln"
    vuln.mkdir()
    (vuln / "requirements.txt").write_text("pillow==9.0.0\n")
    proc = trivy(tmp, cache, vuln,
                 ["fs", "--scanners", "vuln",
                  "--severity", "HIGH,CRITICAL", "--exit-code", "1",
                  "--format", "json", "--quiet", "/scan"])
    report = json.loads(proc.stdout) if proc.stdout.strip() else {}
    vulns = [v for r in report.get("Results", [])
             for v in (r.get("Vulnerabilities") or [])]
    check(proc.returncode == 1 and len(vulns) >= 1,
          "trivy fs vulnerable pin caught exit 1")

    fake = "AKIA" + "Q7X2MPLKDRWZAB34"
    secret = tmp / "tsecret"
    secret.mkdir()
    (secret / "config.txt").write_text(
        f"aws_access_key_id = {fake}\n")
    proc = trivy(tmp, cache, secret,
                 ["fs", "--scanners", "secret", "--exit-code", "1",
                  "--format", "json", "--quiet", "/scan"])
    report = json.loads(proc.stdout) if proc.stdout.strip() else {}
    secrets = [s for r in report.get("Results", [])
               for s in (r.get("Secrets") or [])]
    check(proc.returncode == 1 and len(secrets) >= 1,
          "trivy fs secret caught exit 1")
    check(fake not in proc.stdout, "trivy secret report redacted")

    misconf = tmp / "tmisconf"
    misconf.mkdir()
    (misconf / "Dockerfile").write_text(
        "FROM alpine:latest\nUSER root\nCMD [\"sh\"]\n")
    proc = trivy(tmp, cache, misconf,
                 ["config", "--exit-code", "1",
                  "--format", "json", "--quiet", "/scan"])
    report = json.loads(proc.stdout) if proc.stdout.strip() else {}
    fails = [m for r in report.get("Results", [])
             for m in (r.get("Misconfigurations") or [])
             if m.get("Status") == "FAIL"]
    check(proc.returncode == 1 and len(fails) >= 1,
          "trivy config misconfig caught exit 1")


def main() -> int:
    # Trivy container writes its DB cache as root; runner is
    # ephemeral, cleanup perm error must not mask POC result
    # (run 53225956335: all PASS, cleanup PermissionError).
    with tempfile.TemporaryDirectory(
            ignore_cleanup_errors=True) as td:
        tmp = Path(td)
        exe = fetch_gitleaks(tmp)
        gitleaks_poc(exe, tmp)
        trivy_poc(tmp)
    print("security-scan POC PASS: gitleaks dir/git/stdin + "
          "trivy fs vuln/secret + config, redacted, "
          "production NOT_VERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
