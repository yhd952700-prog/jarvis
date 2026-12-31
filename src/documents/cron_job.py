"""Real job: export a folder of crontab files to a CSV schedule inventory.

Schedule validation by croniter (MIT, already in lock); hand regex
deleted. Command text is never exported, so tokens in a job line
cannot reach the CSV or manifest. Env assignments are skipped. A bad
file is recorded failed (exception class only); never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
from croniter import croniter
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "schedule", "kind", "has_command"]
_SHORTCUTS = {"@reboot", "@yearly", "@annually", "@monthly", "@weekly", "@daily", "@midnight", "@hourly"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _rows(raw: bytes) -> List[Dict[str, str]]:
    text = raw.decode("utf-8-sig")
    rows: List[Dict[str, str]] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        head, _, rest = line.partition(" ")
        if head in _SHORTCUTS and rest.strip():
            if croniter.is_valid(head):
                rows.append({"schedule": head, "kind": "shortcut", "has_command": "true"})
            continue
        if "=" in head and head.split("=", 1)[0].replace("_", "").isalnum():
            continue  # env assignment
        parts = line.split(None, 5)
        if len(parts) == 6:
            schedule = " ".join(parts[:5])
            if croniter.is_valid(schedule):
                rows.append({"schedule": schedule, "kind": "fields", "has_command": "true"})
    if not rows:
        raise ValueError("no cron entries")
    return rows


def export_cron_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)
    paths = sorted(p for p in src.rglob("*") if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries: List[Dict[str, Any]] = []
    records: List[Dict[str, str]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() not in (".crontab", ".cron"):
            skipped += 1
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("too large")
            raw = _read_bounded_bytes(path, MAX_BYTES)
            rows = _rows(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed", "error": type(exc).__name__})
            continue
        converted += 1
        records.extend({"source": rel, **row} for row in rows)
        entries.append({"source": rel, "status": "converted",
                        "source_sha256": _sha256(raw), "source_bytes": len(raw)})
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "cron-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
