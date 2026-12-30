"""Real job: export a folder of .env files to a key inventory CSV.

Wiring, not a new parser: parsing goes through the existing sole
authority ``src.common.env_file.parse_env_text``, which delegates
to python-dotenv (BSD-3-Clause, already a declared dependency).
No code copied, no new dependency, no self-built env parser.
Every key becomes one CSV row (source/key/has_value); values are
never exported, so secrets in an env file cannot reach the CSV
or the beside ``manifest.json`` (per-file status and SHA-256).
A bad file is recorded failed; it never aborts the folder and
never produces a fake row. Local files only, no network.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from src.common.env_file import parse_env_text

MAX_FILES = 500
FIELDS = ["source", "key", "has_value"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _is_env_file(name: str) -> bool:
    lower = name.lower()
    return (lower == ".env" or lower.startswith(".env.")
            or lower.endswith(".env"))


def export_env_keys_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every env key in ``src_dir`` inventory to CSV."""
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries: List[Dict[str, Any]] = []
    records: List[Dict[str, Any]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if not _is_env_file(path.name):
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            if b"\x00" in raw:
                raise ValueError("binary content")
            text = raw.decode("utf-8-sig", errors="strict")
            values = parse_env_text(text)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": type(exc).__name__})
            continue
        converted += 1
        for key, value in values.items():
            records.append({"source": rel, "key": key,
                            "has_value": "yes" if value else "no"})
        entries.append({"source": rel, "status": "converted",
                        "keys": len(values),
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "env-keys-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "keys": len(records), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
