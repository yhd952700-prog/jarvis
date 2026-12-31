"""Real job: export a folder of .log files to a CSV inventory.

Wiring: pygrok 1.0.0 (MIT) Grok predefined TIMESTAMP_ISO8601 /
LOGLEVEL patterns count lines and ERROR/WARNING lines and list
first/last ISO timestamps only; hand regex deleted. Log body text is
never exported, so secrets inside a log cannot reach the CSV or
manifest. A bad file is recorded failed (exception class only);
never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List
from pygrok import Grok
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "lines", "error_lines", "warning_lines",
          "first_timestamp", "last_timestamp"]
_TS_GROK = Grok(r"^%{TIMESTAMP_ISO8601:ts}")
_LEVEL_GROK = Grok(r"%{LOGLEVEL:level}")
_ERROR_LEVELS = {"ERROR", "FATAL", "CRITICAL"}
_WARNING_LEVELS = {"WARN", "WARNING"}


def _timestamp(line: str) -> str:
    match = _TS_GROK.match(line)
    if not match:
        return ""
    ts = match["ts"][:19]
    if (len(ts) < 19 or ts[4] != "-" or ts[7] != "-" or ts[10] not in "T "
            or ts[13] != ":" or ts[16] != ":"):
        return ""
    if not all(c.isdigit() for i, c in enumerate(ts)
               if i not in (4, 7, 10, 13, 16)):
        return ""
    return ts


def _levels(line: str) -> set:
    found = set()
    pos = 0
    while pos < len(line):
        match = _LEVEL_GROK.match(line[pos:])
        if not match:
            break
        level = match["level"]
        idx = line.find(level, pos)
        if idx < 0:
            break
        before = line[idx - 1] if idx > 0 else " "
        after = line[idx + len(level)] if idx + len(level) < len(line) else " "
        if not (before.isalnum() or before == "_") and \
                not (after.isalnum() or after == "_"):
            found.add(level)
        pos = idx + 1
    return found


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    text = raw.decode("utf-8-sig", errors="strict")
    lines = text.splitlines()
    stamps = [ts for ln in lines if (ts := _timestamp(ln))]
    return {"lines": str(len(lines)),
            "error_lines": str(sum(1 for ln in lines
                                   if _levels(ln) & _ERROR_LEVELS)),
            "warning_lines": str(sum(1 for ln in lines
                                     if _levels(ln) & _WARNING_LEVELS)),
            "first_timestamp": stamps[0] if stamps else "",
            "last_timestamp": stamps[-1] if stamps else ""}


def export_log_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".log":
            skipped += 1
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("too large")
            raw = _read_bounded_bytes(path, MAX_BYTES)
            row = _row(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed", "error": type(exc).__name__})
            continue
        converted += 1
        records.append({"source": rel, **row})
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
        "job": "log-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
