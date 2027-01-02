"""Batch 42 whole-official POC: security-audit-skill + uptime-kuma.

security-audit-skill at pinned commit
ff8913ca900023b4b50b7d0db54fb9c321d7d29f
(cloudflare/security-audit-skill, MIT verbatim LICENSE
"MIT License" + "Copyright (c) 2025-2026 Cloudflare,
Inc." + "Permission is hereby granted, free of charge"
read at the pin): official set fetched whole at the pin
(637 files, skills/security-audit 85 files, SKILL.md
frontmatter name security-audit) and its official
zero-dependency validator tests run whole (node --test
validate-findings + validate-coverage-ledger +
safe-open, 144 tests). No audit run, no model call, no
live exploitation, no outbound disclosure.
Division: shipped Jarvis skill catalogue (which already
carries the doc-only cloudflare-security-audit
extraction at this same pin) stays sole shipped skill
authority, security_evidence_value stays sole
security-evidence shape authority and the approval gate
stays sole outbound/execution authority -- queue
class-2 pinned preset only, not bundled, no second
audit authority, src zero import.

uptime-kuma 2.5.14 at pinned commit
5cd15a390ba4d13e40f6d12a24ac7cc04fbaced0
(louislam/uptime-kuma, MIT verbatim LICENSE "MIT
License" + "Copyright (c) 2021 Louis Lam" +
"Permission is hereby granted, free of charge" read at
the pin; package.json name uptime-kuma version 2.5.14
license MIT): official set fetched whole at the pin
(805 files, 109 notification-provider modules) and its
official zero-dependency monitor-conditions backend
tests run whole (node --test test-evaluator +
test-expressions + test-operators, 21 tests). No server
started, no monitor created, no notification sent, no
Docker socket touched.
Division: shipped monitor_value/health_value stay sole
monitor/health judgement authorities and the approval
gate stays sole outbound authority -- queue class-2
pinned preset only, not bundled, no second monitoring
authority, src zero import.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

SA_PIN = "ff8913ca900023b4b50b7d0db54fb9c321d7d29f"
UK_PIN = "5cd15a390ba4d13e40f6d12a24ac7cc04fbaced0"


def fetch_whole(tmp: Path, name: str, url: str,
                pin: str) -> Path:
    repo = tmp / name
    repo.mkdir()
    for cmd in (["git", "init", "-q", str(repo)],
                ["git", "-C", str(repo), "remote", "add",
                 "origin", url],
                ["git", "-C", str(repo), "fetch", "-q",
                 "--depth", "1", "origin", pin],
                ["git", "-C", str(repo), "checkout", "-q",
                 "FETCH_HEAD"]):
        subprocess.run(cmd, check=True, timeout=900)
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
        timeout=60).stdout.strip()
    assert head == pin, head
    return repo


def files_of(repo: Path):
    return [p for p in repo.rglob("*")
            if p.is_file() and ".git" not in p.parts]


def node_tests(repo: Path, rels, expect: int) -> int:
    out = subprocess.run(
        ["node", "--test", *rels], cwd=repo, check=True,
        capture_output=True, text=True,
        timeout=900).stdout
    passed = [ln for ln in out.splitlines()
              if ln.strip().startswith(("ℹ pass", "pass "))]
    assert passed, out[-2000:]
    count = int(passed[-1].split()[-1])
    assert count == expect, (count, out[-2000:])
    assert "fail 0" in out, out[-2000:]
    return count


def security_audit_half(tmp: Path) -> None:
    repo = fetch_whole(
        tmp, "security-audit-skill",
        "https://github.com/cloudflare/"
        "security-audit-skill.git", SA_PIN)
    licence = (repo / "LICENSE").read_text(
        encoding="utf-8")
    assert "MIT License" in licence
    assert "Copyright (c) 2025-2026 Cloudflare, Inc." \
        in licence
    assert "Permission is hereby granted, free of " \
        "charge" in licence
    files = files_of(repo)
    assert len(files) == 637, len(files)
    skill_dir = repo / "skills" / "security-audit"
    skill_files = [p for p in skill_dir.rglob("*")
                   if p.is_file()]
    assert len(skill_files) == 85, len(skill_files)
    skill = (skill_dir / "SKILL.md").read_text(
        encoding="utf-8")
    front = skill.split("---", 2)[1]
    assert "name: security-audit" in front, front
    assert "description:" in front, front
    count = node_tests(repo, [
        "skills/security-audit/"
        "validate-findings.test.cjs",
        "skills/security-audit/"
        "validate-coverage-ledger.test.cjs",
        "skills/security-audit/safe-open.test.cjs"], 144)
    print(f"SECURITY_AUDIT_POC pin={SA_PIN[:12]} "
          f"files={len(files)} "
          f"skill_files={len(skill_files)} "
          f"official_tests={count} pass")


def uptime_kuma_half(tmp: Path) -> None:
    repo = fetch_whole(
        tmp, "uptime-kuma",
        "https://github.com/louislam/uptime-kuma.git",
        UK_PIN)
    licence = (repo / "LICENSE").read_text(
        encoding="utf-8")
    assert "MIT License" in licence
    assert "Copyright (c) 2021 Louis Lam" in licence
    assert "Permission is hereby granted, free of " \
        "charge" in licence
    files = files_of(repo)
    assert len(files) == 805, len(files)
    pkg = json.loads((repo / "package.json").read_text(
        encoding="utf-8"))
    assert pkg["name"] == "uptime-kuma", pkg["name"]
    assert pkg["version"] == "2.5.14", pkg["version"]
    assert pkg["license"] == "MIT", pkg["license"]
    providers = sorted(
        (repo / "server" / "notification-providers")
        .glob("*.js"))
    assert len(providers) == 109, len(providers)
    count = node_tests(repo, [
        "test/backend-test/monitor-conditions/"
        "test-evaluator.js",
        "test/backend-test/monitor-conditions/"
        "test-expressions.js",
        "test/backend-test/monitor-conditions/"
        "test-operators.js"], 21)
    print(f"UPTIME_KUMA_POC pin={UK_PIN[:12]} "
          f"version=2.5.14 files={len(files)} "
          f"notification_providers={len(providers)} "
          f"official_tests={count} pass")


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        security_audit_half(tmp)
        uptime_kuma_half(tmp)
    print("BATCH42_POC_OK "
          "security-audit-skill+uptime-kuma", flush=True)


if __name__ == "__main__":
    main()
