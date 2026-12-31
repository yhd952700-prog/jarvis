"""Real job: export a folder of .stl (3D mesh) files to CSV.

Wiring, not a new parser: parsed via numpy-stl (BSD-3-Clause), the
single STL parsing authority; hand line/struct counting deleted
wiring125. Counts only: format, facets,
vertices. Solid names, binary header, coordinates and normals are
never exported. Bad file recorded failed, never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
from pathlib import Path
from typing import Any, Dict, List

from stl import Mode, mesh
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "format", "facet_count", "vertex_count"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    # Mode selection only (some binary files start with b"solid", so an
    # ASCII attempt that yields no facets falls through to binary);
    # all parsing/counting is numpy-stl. It silently returns zero
    # facets for garbage/empty input, so zero is fail-closed here.
    facets = 0
    fmt = "binary"
    if raw.lstrip().lower().startswith(b"solid"):
        try:
            facets = len(mesh.Mesh.from_file(
                "inventory.stl", fh=io.BytesIO(raw), mode=Mode.ASCII).data)
            fmt = "ascii"
        except RuntimeError:
            facets = 0  # binary file whose header starts with "solid"
    if facets == 0:
        facets = len(mesh.Mesh.from_file(
            "inventory.stl", fh=io.BytesIO(raw), mode=Mode.BINARY).data)
        fmt = "binary"
    if facets == 0:
        raise ValueError("empty stl")
    return {"format": fmt, "facet_count": str(facets),
            "vertex_count": str(3 * facets)}


def export_stl_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    import json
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
        if path.suffix.lower() != ".stl":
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
        "job": "stl-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
