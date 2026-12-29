"""Real job: export a folder of JSON records (.json/.jsonl) to one CSV.

Wiring, not a new parser: parsing/serialising goes through the sole
``src.common.json_codec`` exit (pydantic-core, MIT, parses; orjson
serialises nested cells; both already declared, no code copied, no
new dependency), CSV writing through the standard library. A .json
file holds one object or a list of objects; a .jsonl file holds one
object per line. Columns are the union of record keys in first-seen
order plus ``source``; nested values land as compact JSON text.
``manifest.json`` beside the output records per-file SHA-256 so
delivery can be verified byte for byte. A corrupt file (or a corrupt
.jsonl line) is recorded failed; it never aborts the folder and never
produces a fake row.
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

from src.common.json_codec import dumps_json, loads_json

MAX_FILES = 500
MAX_RECORDS = 100000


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


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return dumps_json(value)
    return str(value)


def _records_from_json(raw: bytes) -> List[Dict[str, Any]]:
    data = loads_json(raw)
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list) and all(isinstance(r, dict) for r in data):
        return data
    raise ValueError("top level is not an object or list of objects")


def _records_from_jsonl(raw: bytes) -> tuple:
    records: List[Dict[str, Any]] = []
    failed_lines = 0
    for line in raw.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        try:
            data = loads_json(line)
            if not isinstance(data, dict):
                raise ValueError("line is not an object")
        except Exception:
            failed_lines += 1
            continue
        records.append(data)
    if not records and failed_lines:
        raise ValueError("no usable jsonl lines")
    return records, failed_lines


def export_json_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every .json/.jsonl record in ``src_dir`` (recursive) to CSV."""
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
    entries = []
    columns: List[str] = []
    records: List[tuple] = []  # (record, source rel)
    converted = failed = failed_lines = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        suffix = path.suffix.lower()
        if suffix not in (".json", ".jsonl"):
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            if suffix == ".jsonl":
                file_records, bad = _records_from_jsonl(raw)
            else:
                file_records, bad = _records_from_json(raw), 0
        except Exception as exc:  # corrupt file: record, never abort folder
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        failed_lines += bad
        for record in file_records[:MAX_RECORDS]:
            for key in record:
                if key not in columns and key != "source":
                    columns.append(key)
            records.append((record, rel))
        entries.append({"source": rel, "status": "converted",
                        "records": len(file_records), "failed_lines": bad,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(columns + ["source"])
    for record, rel in records:
        writer.writerow([_cell(record.get(col)) for col in columns] + [rel])
    body = buf.getvalue().encode("utf-8")
    _atomic_write(out, body)

    manifest: Dict[str, Any] = {
        "job": "json-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "records": len(records), "failed": failed,
        "failed_lines": failed_lines, "skipped": skipped,
        "columns": columns, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
