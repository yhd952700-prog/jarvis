#!/usr/bin/env python3
"""Backend cutover rehearsal tool (stdlib only).

Turns docs/BACKEND-CUTOVER-EXECUTABLE-20261229.md into executable
checks: health assessment (fail-closed rollback triggers), backup
tar+sha256, traversal-safe restore. Does NOT switch the resident
gateway; CI-green pin + cutover remain owed (half-finished is not
repayment). Never reads secret values; backup is whole-directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tarfile
import urllib.request
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_backup(source: Path, archive: Path) -> str:
    if not source.is_dir():
        raise ValueError(f"backup source not a directory: {source}")
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "w:gz") as tar:
        for item in sorted(source.rglob("*")):
            tar.add(item, arcname=str(item.relative_to(source)),
                    recursive=False)
    return sha256_file(archive)


def restore_backup(archive: Path, destination: Path,
                   expected_sha256: str | None = None) -> None:
    if expected_sha256 is not None and \
            sha256_file(archive) != expected_sha256:
        raise ValueError("backup sha256 mismatch; refusing restore")
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            target = (root / member.name).resolve()
            if root != target and root not in target.parents:
                raise ValueError(f"unsafe path in backup: {member.name}")
            if member.issym() or member.islnk():
                raise ValueError(f"link in backup refused: {member.name}")
        tar.extractall(root, filter="data")


def assess_health(status_code: int, payload: dict | None,
                  expected_commit: str | None) -> list[str]:
    """Return rollback-trigger reasons; empty list means pass."""
    reasons: list[str] = []
    if status_code != 200:
        reasons.append(f"health status {status_code} != 200")
    if not isinstance(payload, dict):
        reasons.append("health payload not an object")
        return reasons
    if payload.get("routes_loading") is True:
        reasons.append("routes still loading")
    if payload.get("routes_failed") is True:
        reasons.append("routes_failed=true")
    if expected_commit:
        commit = str(payload.get("commit") or "")
        if not commit or not expected_commit.startswith(commit) \
                and not commit.startswith(expected_commit):
            reasons.append(
                f"commit {commit or 'missing'} != pin {expected_commit}")
    return reasons


def fetch_health(base_url: str, timeout: float = 10.0):
    url = base_url.rstrip("/") + "/v1/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status, json.loads(
                response.read().decode("utf-8"))
    except Exception as exc:  # fail-closed: unreachable = rollback
        return 0, {"error": type(exc).__name__}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    health = sub.add_parser("health")
    health.add_argument("--base-url", required=True)
    health.add_argument("--expected-commit")
    backup = sub.add_parser("backup")
    backup.add_argument("--source", required=True, type=Path)
    backup.add_argument("--archive", required=True, type=Path)
    restore = sub.add_parser("restore")
    restore.add_argument("--archive", required=True, type=Path)
    restore.add_argument("--destination", required=True, type=Path)
    restore.add_argument("--expected-sha256")
    args = parser.parse_args(argv)
    if args.command == "health":
        code, payload = fetch_health(args.base_url)
        reasons = assess_health(code, payload, args.expected_commit)
        print(json.dumps({"status": code, "payload": payload,
                          "rollback_reasons": reasons},
                         ensure_ascii=False))
        return 1 if reasons else 0
    if args.command == "backup":
        print(create_backup(args.source, args.archive))
        return 0
    restore_backup(args.archive, args.destination, args.expected_sha256)
    print("restored")
    return 0


if __name__ == "__main__":
    sys.exit(main())
