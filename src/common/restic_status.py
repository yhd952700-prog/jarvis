"""Restic backup face single exit (SBOM winner batch 3).

Choose-one: restic 0.20.0 (restic/restic, BSD-2-Clause
whole repo) wins the backup face; it already beat Kopia
in the 2026-12-20 measured trial and is the sole
incremental dedup engine behind src/backup/restic_engine.py
(Jarvis owns manifest/retention, repo password derived
from backup.key seed, restore hash-reconciled). rclone
(MIT) is the loser and is not installed: it is a cloud
sync tool, installing it would create a second
sync/backup authority with plaintext remote credentials
(docs/RCLONE-AUDIT-20261229.md); design learned only
(checksum/bisync discipline). Whole official usage:
official single binary, archive sha256 pinned in
packaging/restic-manifest.json, staged into
runtime-restic/ at package build; Actions POC
(scripts/restic_poc.py) downloads the pinned official
archive, verifies sha256, and runs init/backup/
snapshots/check/restore roundtrip on synthetic data.
Status only here, never executed, no repo touched.
Zero self-built deleted honestly: the self-built age
full-archive face stays (different job), no duplicate
backup engine existed to delete. Real account/remote
repo and Windows bundled binary NOT_VERIFIED.
"""
from __future__ import annotations

from typing import Any

from src.backup.restic_engine import incremental_engine_status

__all__ = ["PINNED_VERSION", "restic_status"]

PINNED_VERSION = "0.20.0"


def restic_status() -> dict[str, Any]:
    engine = incremental_engine_status()
    return {
        "provider": "restic",
        "licence": "BSD-2-Clause",
        "pinned_version": PINNED_VERSION,
        "installed": engine["binary_available"],
        "bundled": engine["bundled"],
        "runs_restic": False,
        "approval_required": True,
        "note": (
            "status only; BSD-2-Clause whole official binary "
            "0.20.0 sha256 pin, rclone loser not installed "
            "(second sync authority), Actions init/backup/"
            "restore roundtrip POC only, no repo touched, "
            "real remote/Windows NOT_VERIFIED, "
            "zero self-built deleted"),
    }
