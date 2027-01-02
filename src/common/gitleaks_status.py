"""gitleaks secret-scan face single exit (SBOM winner batch 9).

Licence first: gitleaks is MIT (upstream LICENSE re-read
2027-01-01); no restricted code taken. Whole official usage:
official release tarball 8.30.1 sha256-pinned in every CI
surface (ci.yml / ci-cd.yml / tools-verify.yml /
security-scan-verify.yml), official pre-commit hook
(gitleaks/gitleaks rev v8.30.1, git --pre-commit --redact
--staged), .gitleaks.toml default rules + exact-value
allowlist, .gitleaks-baseline.json registered false
positives, --redact always (secret values never echoed).
Modern verbs dir/git/stdin (detect/protect deprecated
v8.19) exercised whole in the Actions POC
(scripts/security_scan_poc.py): clean dir passes, planted
fake key caught redacted, git-history and stdin scans
catch. Jarvis runtime leak_scan stays the diagnostic/
release diff-scan single exit (not a second scanner
implementation), so zero self-built deleted honestly.
Status only here: scanner never executed, no repo scanned,
no secret read. Production secret-rotation / incident
response NOT_VERIFIED.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["PINNED_VERSION", "TARBALL_SHA256", "gitleaks_status"]

PINNED_VERSION = "8.30.1"
TARBALL_SHA256 = (
    "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb")


def gitleaks_status() -> dict[str, Any]:
    # PATH probe only; scanner never executed.
    return path_tool_status(
        'gitleaks', 'MIT', ('gitleaks',),
        'runs_gitleaks',
        'status only; MIT official tarball 8.30.1 sha256 pin '
        'across CI surfaces + official pre-commit hook, '
        'dir/git/stdin whole usage in Actions POC, --redact '
        'always, not shipped, production rotation '
        'NOT_VERIFIED, zero self-built deleted',
        pinned_version=PINNED_VERSION)
