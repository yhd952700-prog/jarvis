"""Real job: export a folder of systemd .service units to a CSV inventory.

Wiring: stdlib ``configparser.RawConfigParser`` (PSF licence)
reads the INI-like unit text; duplicate keys fail closed instead of
silently dropping rows. No code copied, no new dependency.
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
import configparser
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "section", "key", "value", "has_value"]
SAFE_VALUE_KEYS = {"Description", "After", "Wants", "Type", "Restart", "WantedBy"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _rows(raw: bytes) -> List[Dict[str, str]]:
    text = raw.decode("utf-8-sig")
    parser = configparser.RawConfigParser(strict=True)
    parser.optionxform = str  # type: ignore[assignment]
    parser.read_string(text)
    rows: List[Dict[str, str]] = []
    for section in parser.sections():
        for key, value in parser.items(section, raw=True):
            value = (value or "").strip()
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
        "job": "service-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
