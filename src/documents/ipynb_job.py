"""Real job: export a folder of .ipynb (Jupyter notebook) files to CSV.

Wiring, not a new parser: notebook parsing/validation goes directly
through nbformat (BSD-3-Clause, declared in pyproject.toml and
NOTICE.md; no code copied) -- the hand-rolled JSON structure counter
it replaces accepted structurally invalid notebooks. Counts only: cells by type (code/markdown/raw/other),
outputs, executed code cells, has_kernelspec/has_language_info flags,
nbformat version numbers. Cell source, output text and metadata
values are never exported. Bad file recorded failed, never aborts.
Local only.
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
FIELDS = [
    "source",
    "cell_count",
    "code_cell_count",
    "markdown_cell_count",
    "raw_cell_count",
    "other_cell_count",
    "output_count",
    "executed_code_count",
    "has_kernelspec",
    "has_language_info",
    "nbformat",
    "nbformat_minor",
]
_TYPE_FIELD = {
    "code": "code_cell_count",
    "markdown": "markdown_cell_count",
    "raw": "raw_cell_count",
}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    import nbformat

    nb = nbformat.reads(raw.decode("utf-8"), as_version=4)
    counts = {k: 0 for k in FIELDS[1:]}
    for cell in nb.cells:
        counts[_TYPE_FIELD.get(cell.get("cell_type"), "other_cell_count")] += 1
        outputs = cell.get("outputs")
        if isinstance(outputs, list):
            counts["output_count"] += len(outputs)
        if cell.get("cell_type") == "code" and isinstance(
            cell.get("execution_count"), int
        ):
            counts["executed_code_count"] += 1
    counts["cell_count"] = len(nb.cells)
    meta = nb.metadata
    counts["has_kernelspec"] = 1 if isinstance(meta.get("kernelspec"), dict) else 0
    counts["has_language_info"] = (
        1 if isinstance(meta.get("language_info"), dict) else 0
    )
    counts["nbformat"] = int(nb.nbformat)
    counts["nbformat_minor"] = int(nb.nbformat_minor)
    return {k: str(v) for k, v in counts.items()}


def export_ipynb_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".ipynb":
            skipped += 1
            continue
        try:
            raw = _read_bounded_bytes(path, MAX_BYTES)
            row = _row(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed", "error": type(exc).__name__})
            continue
        converted += 1
        records.append({"source": rel, **row})
        entries.append(
            {
                "source": rel,
                "status": "converted",
                "source_sha256": _sha256(raw),
                "source_bytes": len(raw),
            }
        )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "ipynb-to-csv",
        "source_dir": str(src),
        "output": str(out),
        "output_sha256": _sha256(body),
        "output_bytes": len(body),
        "converted": converted,
        "entries_count": len(records),
        "failed": failed,
        "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(
        out.parent / "manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    return manifest
