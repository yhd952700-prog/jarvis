"""trivy vulnerability-scan face single exit (SBOM batch 9).

Licence first: trivy is Apache-2.0 (upstream LICENSE
re-read 2027-01-01); the vulnerability DB is downloaded
by the tool at scan time in CI only, never redistributed.
Whole official usage: official image aquasec/trivy:0.77.0
digest-pinned in ci.yml (SARIF report + HIGH/CRITICAL
--exit-code 1 hard gate with .trivyignore, currently zero
entries -- fixable CVEs are fixed, never ignored) and
ci-cd.yml; fs/config/secret scanners exercised whole in
the Actions POC (scripts/security_scan_poc.py): clean fs
passes, planted vulnerable pin and misconfig Dockerfile
caught with exit-code gate, JSON report parsed. No
self-built vulnerability scanner existed, so zero
self-built deleted honestly; sbom_value judged-report
layer retained as product contract, not a second scanner.
Status only here: scanner never executed, Docker never
started, no target scanned. Production image-registry
scanning / DB mirror NOT_VERIFIED.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["IMAGE", "PINNED_VERSION", "trivy_status"]

PINNED_VERSION = "0.77.0"
IMAGE = "aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"


def trivy_status() -> dict[str, Any]:
    # PATH probe only (docker presence); scanner never executed.
    return path_tool_status(
        'trivy', 'Apache-2.0', ('docker',),
        'runs_trivy',
        'status only; Apache-2.0 official image 0.77.0 '
        'digest pin, HIGH/CRITICAL fs hard gate + SARIF in '
        'CI, fs/config/secret whole usage in Actions POC, '
        '.trivyignore zero entries, not shipped, production '
        'registry scan NOT_VERIFIED, zero self-built deleted',
        pinned_version=PINNED_VERSION)
