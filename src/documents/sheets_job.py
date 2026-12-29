"""Real job: merge a folder of spreadsheets into one workbook.

Wiring, not a new parser: XLSX read/write goes directly through
openpyxl (MIT, declared in pyproject.toml; no code copied), CSV
through the standard library. Each source file becomes one sheet
(name order); ``manifest.json`` beside the output records per-file
rows and SHA-256 so delivery can be verified byte for byte. A
corrupt spreadsheet is recorded failed; it never aborts the folder
and never produces a fake sheet.
"""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List

from src.documents.convert_job import _atomic_write, _sha256

MAX_FILES = 500
_BAD_SHEET_CHARS = re.compile(r"[\[\]:*?/\\]")


def _sheet_name(stem: str, taken: set) -> str:
    name = _BAD_SHEET_CHARS.sub("_", stem).strip()[:31] or "sheet"
    base, n = name, 2
    while name in taken:
        suffix = f"_{n}"
        name = base[: 31 - len(suffix)] + suffix
        n += 1
    taken.add(name)
    return name


def _read_rows(path: Path, body: bytes) -> List[list]:
    if path.suffix.lower() == ".csv":
        text = body.decode("utf-8-sig")
        return [row for row in csv.reader(io.StringIO(text))]
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(body), read_only=True, data_only=True)
    try:
        ws = wb.active
        return [list(row) for row in ws.iter_rows(values_only=True)]
    finally:
        wb.close()


def merge_sheets(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Merge every XLSX/CSV in ``src_dir`` into one workbook ``out_file``."""
    from openpyxl import Workbook

    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".xlsx":
        raise ValueError("输出文件须为 .xlsx")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    wb.remove(wb.active)
    taken: set = set()
    entries = []
    merged = failed = skipped = total_rows = 0
    for path in sorted(p for p in src.iterdir() if p.is_file())[:MAX_FILES]:
        if path.suffix.lower() not in (".xlsx", ".csv"):
            skipped += 1
            entries.append({"source": path.name, "status": "skipped",
                            "error": "不支持的后缀"})
            continue
        body = path.read_bytes()
        entry: Dict[str, Any] = {
            "source": path.name,
            "source_sha256": _sha256(body),
            "source_bytes": len(body),
        }
        try:
            rows = _read_rows(path, body)
        except Exception as exc:  # corrupt sheet: record, never abort folder
            failed += 1
            entry.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        sheet = _sheet_name(path.stem, taken)
        ws = wb.create_sheet(sheet)
        for row in rows:
            ws.append(row)
        merged += 1
        total_rows += len(rows)
        entry.update(status="merged", sheet=sheet, rows=len(rows))
        entries.append(entry)

    if merged == 0:
        raise ValueError("没有可合并的表格")
    buf = io.BytesIO()
    wb.save(buf)
    body = buf.getvalue()
    _atomic_write(out, body)

    manifest: Dict[str, Any] = {
        "job": "sheets-merge",
        "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "merged": merged, "failed": failed, "skipped": skipped,
        "total_rows": total_rows,
        "files": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
