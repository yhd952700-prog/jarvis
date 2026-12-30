"""Real job: export a folder of .obj (Wavefront) 3D files to CSV.

Wiring, not a new parser: line-prefix counts only via stdlib (PSF).
Counts only: vertices, texcoords, normals, faces, material presence.
Object/group/material names, material library, comments and vertex
coordinates are never exported. Bad file recorded failed, never
aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "vertex_count", "texcoord_count", "normal_count",
          "face_count", "has_material"]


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
    counts = {"v": 0, "vt": 0, "vn": 0, "f": 0}
    has_material = False
    for line in raw.decode("utf-8", errors="strict").splitlines():
        parts = line.split(None, 1)
        if not parts:
            continue
        key = parts[0]
        if key in counts:
            counts[key] += 1
        elif key in ("usemtl", "mtllib"):
            has_material = True
    if counts["v"] == 0 or counts["f"] == 0:
        raise ValueError("empty obj")
    return {"vertex_count": str(counts["v"]),
            "texcoord_count": str(counts["vt"]),
            "normal_count": str(counts["vn"]),
            "face_count": str(counts["f"]),
            "has_material": "true" if has_material else "false"}


def export_obj_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".obj":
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
        "job": "obj-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
