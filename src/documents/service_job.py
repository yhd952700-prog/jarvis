"""Real job: export a folder of systemd .service units to a CSV inventory.

Wiring, not a new unit parser engine: stdlib ``re`` (PSF licence)
reads the INI-like unit text. No code copied, no new dependency.
Only source/section/key/has_value are exported for every key, plus
the value for a small safe whitelist (Description/After/Wants/Type/
Restart/WantedBy). ExecStart/Environment and every other value are
never exported, so tokens in a unit cannot reach the CSV or
manifest. A bad file is recorded failed (exception class only); it
never aborts the folder. Local files only.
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
FIELDS = ["source", "section", "key", "value", "has_value"]
SAFE_VALUE_KEYS = {"Description", "After", "Wants", "Type", "Restart", "WantedBy"}
_SECTION = re.compile(r"^\[([A-Za-z][A-Za-z0-9_-]*)\]$")
_KV = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*)\s*=\s*(.*)$")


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
    section = ""
    for raw_line in text.replace("\r\n", "\n").split("\n"):
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        match = _SECTION.match(line)
        if match:
            section = match.group(1)
            continue
        match = _KV.match(line)
        if match and section:
            key, value = match.group(1), match.group(2).strip()
            rows.append({
                "section": section, "key": key,
                "value": value if key in SAFE_VALUE_KEYS else "",
                "has_value": "true" if value else "false",
            })
    if not rows:
        raise ValueError("no unit entries")
    return rows


def export_service_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".service":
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
        "job": "service-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
