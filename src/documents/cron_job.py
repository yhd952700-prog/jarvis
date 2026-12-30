"""Real job: export a folder of crontab files to a CSV schedule inventory.

Wiring, not a cron engine: stdlib ``re`` (PSF licence) reads schedule
fields only. Command text is never exported, so tokens in a job line
cannot reach the CSV or manifest. Env assignments are skipped. A bad
file is recorded failed (exception class only); never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
FIELDS = ["source", "schedule", "kind", "has_command"]
_FIELD = r"[0-9*,/-]+"
_SCHED = re.compile(rf"^({_FIELD} {_FIELD} {_FIELD} {_FIELD} {_FIELD})\s+(.+)$")
_SHORT = re.compile(r"^(@(?:reboot|yearly|annually|monthly|weekly|daily|midnight|hourly))\s+(.+)$")
_ENV = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*=")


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


def _rows(raw: bytes) -> List[Dict[str, str]]:
    text = raw.decode("utf-8-sig")
    rows: List[Dict[str, str]] = []
    for raw_line in text.replace("\r\n", "\n").split("\n"):
        line = raw_line.strip()
        if not line or line.startswith("#") or _ENV.match(line):
            continue
        m = _SHORT.match(line)
        if m:
            rows.append({"schedule": m.group(1), "kind": "shortcut", "has_command": "true"})
            continue
        m = _SCHED.match(line)
        if m:
            rows.append({"schedule": m.group(1), "kind": "fields", "has_command": "true"})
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
        raw = path.read_bytes()
        try:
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
