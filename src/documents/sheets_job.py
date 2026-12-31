"""Real job: merge a folder of spreadsheets into one workbook.

Wiring, not a new parser: XLSX parsing goes through the single
parse authority (knowledge/extractors.read_xlsx_sheets), writing
through the single generation authority
(documents/generate.write_xlsx_workbook), CSV through the standard
library. Each source file becomes one sheet
(name order); ``manifest.json`` beside the output records per-file
rows and SHA-256 so delivery can be verified byte for byte. A
corrupt spreadsheet is recorded failed; it never aborts the folder
and never produces a fake sheet.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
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
    from src.knowledge.extractors import read_xlsx_sheets

    data = read_xlsx_sheets(body)
    return data["sheets"][data["active_index"]][1]


def merge_sheets(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Merge every XLSX/CSV in ``src_dir`` into one workbook ``out_file``."""
    from src.documents.generate import write_xlsx_workbook

    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".xlsx":
        raise ValueError("输出文件须为 .xlsx")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    planned: list = []
    taken: set = set()
    entries = []
    merged = failed = skipped = total_rows = 0
    for path in sorted(p for p in src.iterdir() if p.is_file())[:MAX_FILES]:
        if path.suffix.lower() not in (".xlsx", ".csv"):
            skipped += 1
            entries.append({"source": path.name, "status": "skipped",
                            "error": "不支持的后缀"})
            continue
        if path.stat().st_size > MAX_BYTES:
            failed += 1
            entries.append({"source": path.name, "status": "failed",
                            "error": "ValueError: too large"})
            continue
        body = _read_bounded_bytes(path, MAX_BYTES)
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
        planned.append((sheet, rows))
        merged += 1
        total_rows += len(rows)
        entry.update(status="merged", sheet=sheet, rows=len(rows))
        entries.append(entry)

    if merged == 0:
        raise ValueError("没有可合并的表格")
    body = write_xlsx_workbook(planned)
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


def _cell_text(value: Any) -> str:
    if value is None:
        return ""
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def export_sheets_csv(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Export every sheet of every XLSX in ``src_dir`` to CSV in ``out_dir``.

    XLSX parsing goes through the single parse authority
    (knowledge/extractors.read_xlsx_sheets), CSV writing through the
    standard library. Each sheet becomes ``<stem>__<sheet>.csv`` (collisions
    de-duplicated with ``_2``); a corrupt workbook is recorded failed
    and never aborts the folder or fakes a CSV.
    """
    from src.knowledge.extractors import read_xlsx_sheets

    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries = []
    used_names: Dict[str, int] = {}
    converted = exported_sheets = failed = skipped = total_rows = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".xlsx":
            skipped += 1
            continue
        if path.stat().st_size > MAX_BYTES:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": "ValueError: too large"})
            continue
        raw = _read_bounded_bytes(path, MAX_BYTES)
        try:
            sheets = []
            for title, raw_rows in read_xlsx_sheets(raw)["sheets"]:
                rows = []
                for row in raw_rows:
                    cells = [_cell_text(v) for v in row]
                    while cells and cells[-1] == "":
                        cells.pop()
                    rows.append(cells)
                while rows and not rows[-1]:
                    rows.pop()
                sheets.append((title, rows))
        except Exception as exc:  # corrupt workbook: record, never abort
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        for title, rows in sheets:
            safe = _BAD_SHEET_CHARS.sub("_", title).strip() or "sheet"
            stem = f"{path.stem}__{safe}"
            count = used_names.get(stem, 0) + 1
            used_names[stem] = count
            out_name = f"{stem}.csv" if count == 1 else f"{stem}_{count}.csv"
            buf = io.StringIO()
            csv.writer(buf).writerows(rows)
            body = buf.getvalue().encode("utf-8")
            _atomic_write(out / out_name, body)
            exported_sheets += 1
            total_rows += len(rows)
            entries.append({
                "source": rel, "status": "exported", "sheet": title,
                "output": out_name, "rows": len(rows),
                "source_sha256": _sha256(raw),
                "output_sha256": _sha256(body),
            })

    manifest: Dict[str, Any] = {
        "job": "sheets-to-csv", "source_dir": str(src),
        "output_dir": str(out), "converted": converted,
        "exported_sheets": exported_sheets, "failed": failed,
        "skipped": skipped, "total_rows": total_rows, "entries": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
