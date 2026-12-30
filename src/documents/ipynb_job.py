"""Real job: export a folder of .ipynb (Jupyter notebook) files to CSV.

Wiring, not a new parser: JSON structure counting with stdlib json
only (PSF). Counts only: cells by type (code/markdown/raw/other),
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
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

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


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    doc = json.loads(raw.decode("utf-8"))
    if not isinstance(doc, dict):
        raise ValueError("not ipynb")
    cells = doc.get("cells")
    nbformat = doc.get("nbformat")
    if not isinstance(cells, list) or not isinstance(nbformat, int) or isinstance(nbformat, bool):
        raise ValueError("not ipynb")
    minor = doc.get("nbformat_minor")
    if not isinstance(minor, int) or isinstance(minor, bool):
        minor = 0
    counts = {k: 0 for k in FIELDS[1:]}
    for cell in cells:
        if not isinstance(cell, dict):
            counts["other_cell_count"] += 1
            continue
        counts[_TYPE_FIELD.get(cell.get("cell_type"), "other_cell_count")] += 1
        outputs = cell.get("outputs")
        if isinstance(outputs, list):
            counts["output_count"] += len(outputs)
        if (
            cell.get("cell_type") == "code"
            and isinstance(cell.get("execution_count"), int)
            and not isinstance(cell.get("execution_count"), bool)
        ):
            counts["executed_code_count"] += 1
    counts["cell_count"] = len(cells)
    meta = doc.get("metadata")
    if isinstance(meta, dict):
        counts["has_kernelspec"] = 1 if isinstance(meta.get("kernelspec"), dict) else 0
        counts["has_language_info"] = 1 if isinstance(meta.get("language_info"), dict) else 0
    counts["nbformat"] = nbformat
    counts["nbformat_minor"] = minor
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
        raw = path.read_bytes()
        try:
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
