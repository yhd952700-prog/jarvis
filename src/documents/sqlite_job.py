"""Real job: export every table of a folder of SQLite databases to CSV.

Wiring, not a new parser: parsing is Python's standard library
``sqlite3`` + ``csv`` (PSF License, ships with CPython; zero copy,
zero new dependency, no self-built database/CSV parser). Databases
open read-only (``mode=ro`` URI), user tables only (views and
``sqlite_%`` internals excluded), one ``<stem>__<table>.csv`` per
table plus ``manifest.json`` with source/output SHA-256. BLOB cells
export as ``base64:<data>`` so binary is never silently mangled,
NULL as empty. A corrupt database or one with no user tables is
recorded failed; it never aborts the folder and never produces a
fake success.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes
from src.common.sqlite_connection import connect_sqlite_readonly

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
MAX_TABLES = 500
SUPPORTED_SUFFIXES = {".db", ".sqlite", ".sqlite3"}
_UNSAFE = re.compile(r'[/\\:*?"<>|\x00-\x1f]')


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _cell(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return "base64:" + base64.b64encode(bytes(value)).decode("ascii")
    return value


def _export_db(path: Path, out: Path, used: set) -> List[Dict[str, Any]]:
    con = connect_sqlite_readonly(path.resolve())
    try:
        tables = [row[0] for row in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        if not tables:
            raise ValueError("数据库没有用户表")
        if len(tables) > MAX_TABLES:
            raise ValueError(f"表太多：{len(tables)} > {MAX_TABLES}")
        table_files = []
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            cursor = con.execute(f"SELECT * FROM {quoted}")
            header = [col[0] for col in cursor.description]
            safe = _UNSAFE.sub("_", table) or "table"
            out_name = f"{path.stem}__{safe}.csv"
            n = 2
            while out_name in used:
                out_name = f"{path.stem}__{safe}_{n}.csv"
                n += 1
            used.add(out_name)
            rows = 0
            buffer = io.StringIO(newline="")
            writer = csv.writer(buffer)
            writer.writerow(header)
            for row in cursor:
                writer.writerow([_cell(v) for v in row])
                rows += 1
            body = buffer.getvalue().encode("utf-8")
            _atomic_write(out / out_name, body)
            table_files.append({
                "table": table, "output": out_name, "rows": rows,
                "columns": header, "output_sha256": _sha256(body),
                "output_bytes": len(body),
            })
        return table_files
    finally:
        con.close()


def export_sqlite_csv(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Export every table of every SQLite DB in ``src_dir`` to CSV."""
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
            table_files = _export_db(path, out, used)
        except Exception as exc:  # corrupt DB: record, never abort
            failed += 1
            entry.update(status="failed",
                         error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        converted += 1
        entry.update(status="converted", tables=len(table_files),
                     rows=sum(t["rows"] for t in table_files),
                     table_files=table_files)
        entries.append(entry)

    manifest: Dict[str, Any] = {
        "job": "sqlite-to-csv",
        "source_dir": str(src), "output_dir": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
