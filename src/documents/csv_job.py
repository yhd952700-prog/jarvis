"""Real job: convert a folder of CSV files to JSON.

Wiring, not a new parser: parsing is Python's standard library
``csv`` (PSF License, ships with CPython; zero copy, zero new
dependency, no self-built CSV parser). The first row is the header;
each following row becomes one object keyed by that header, values
kept as the exact strings in the file (no type guessing). A file
with no header, a duplicate header name, or a ragged row (cell count
differing from the header) is recorded failed; it never aborts the
folder and never produces a fake success. One ``.json`` per
converted file plus ``manifest.json`` with source/output SHA-256.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
SUPPORTED_SUFFIXES = {".csv"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _parse_csv(text: str) -> List[Dict[str, str]]:
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    header = reader.fieldnames
    if not header or all(not (name or "").strip() for name in header):
        raise ValueError("CSV 没有表头")
    if len(set(header)) != len(header):
        raise ValueError("CSV 表头重名")
    rows: List[Dict[str, str]] = []
    for row in reader:
        # DictReader parks surplus cells under the None key and fills
        # missing cells with None; either means the row is ragged.
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"CSV 第 {reader.line_num} 行列数与表头不一致")
        rows.append(dict(row))
    return rows


def convert_csv_folder(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Convert every CSV file in ``src_dir`` to JSON in ``out_dir``."""
    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    converted = failed = skipped = 0
    used: set = set()
    for path in sorted(p for p in src.iterdir()
                       if p.is_file() and not p.is_symlink())[:MAX_FILES]:
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
            skipped += 1
            entries.append({"source": path.name, "status": "skipped",
                            "error": "不支持的后缀"})
            continue
        if path.stat().st_size > MAX_BYTES:
            failed += 1
            entries.append({"source": path.name, "status": "failed",
                            "error": "ValueError: too large"})
            continue
        source_bytes = _read_bounded_bytes(path, MAX_BYTES)
        entry: Dict[str, Any] = {
            "source": path.name,
            "source_sha256": _sha256(source_bytes),
            "source_bytes": len(source_bytes),
        }
        try:
            rows = _parse_csv(source_bytes.decode("utf-8-sig"))
            body = (json.dumps(rows, ensure_ascii=False, indent=2)
                    + "\n").encode("utf-8")
        except Exception as exc:  # corrupt CSV: record, never abort
            failed += 1
            entry.update(status="failed",
                         error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        out_name = path.stem + ".json"
        n = 2
        while out_name in used:
            out_name = f"{path.stem}_{n}.json"
            n += 1
        used.add(out_name)
        _atomic_write(out / out_name, body)
        converted += 1
        entry.update(status="converted", output=out_name, rows=len(rows),
                     output_sha256=_sha256(body), output_bytes=len(body))
        entries.append(entry)

    manifest: Dict[str, Any] = {
        "job": "csv-to-json",
        "source_dir": str(src), "output_dir": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
