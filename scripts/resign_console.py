#!/usr/bin/env python3
"""Re-sign the shipped console dist after a rebuild (Wave 3 chain).

Usage (repo root, AFTER rsync promote, console-contract.json excluded):
    python scripts/resign_console.py

Collects every file under ``console/`` except the stamp itself (keys
are ``console/...`` POSIX paths, per ``src/upgrade/console_contract.py``),
rebuilds the stamp with the canonical ``build_stamp`` (same
``api_contract`` / ``frontend_version`` as the previous stamp, fresh
``built_at``), and writes ``console/console-contract.json``.

This is the "重签" step of the serial console discipline:
stage.mjs -> rsync promote (exclude console-contract.json, --delete)
-> resign -> guardrails 5/5 -> OpenAPI verify.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CONSOLE = REPO_ROOT / "console"
STAMP_PATH = CONSOLE / "console-contract.json"

sys.path.insert(0, str(REPO_ROOT))

from src.upgrade.console_contract import (  # noqa: E402
    build_stamp,
    console_files_under,
    read_backend_contract_from_source,
)


def main() -> int:
    previous = {}
    if STAMP_PATH.exists():
        previous = json.loads(STAMP_PATH.read_text(encoding="utf-8"))
    version = str(previous.get("frontend_version") or "0.6.0-a3")
    contract_source = (REPO_ROOT / "src" / "gateway" / "contract.py").read_text(
        encoding="utf-8"
    )
    backend_contract = read_backend_contract_from_source(contract_source)
    files: dict = {}
    for path in sorted(CONSOLE.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        files[rel] = path.read_bytes()
    picked = console_files_under(files)
    stamp = build_stamp(
        picked, backend_contract=backend_contract, version=version
    )
    STAMP_PATH.write_text(
        json.dumps(stamp, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"files under console/: {len(picked)}")
    print(f"fingerprint: {stamp['console_fingerprint']}")
    print(
        f"files: {stamp['console_files']} "
        f"api_contract: {stamp['api_contract']} "
        f"version: {stamp['frontend_version']} "
        f"built_at: {stamp['built_at']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
