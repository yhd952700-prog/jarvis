"""Real job: export a folder of .obj (Wavefront) 3D files to CSV.

Wiring: parsed via tinyobjloader (MIT AND ISC, declared; in-memory
``loads`` only, external .mtl files are never read from disk).
Counts only: vertices, texcoords, normals, faces, material presence.
Object/group/material names, material library, comments and vertex
coordinates are never exported. Bad file recorded failed, never
aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "vertex_count", "texcoord_count", "normal_count",
          "face_count", "has_material"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    from tinyobjloader import loads

    text = raw.decode("utf-8", errors="strict")
    scene = loads(text, triangulate=False)
    if scene.errors:
        raise ValueError("bad obj")
    vertices = len(scene.attrib.vertices)
    faces = sum(len(shape.mesh.num_face_vertices) for shape in scene.shapes)
    if vertices == 0 or faces == 0:
        raise ValueError("empty obj")
    # No .mtl blob is ever supplied, so a named material library or a
    # usemtl reference surfaces only as a parser warning; either one
    # (or a resolved material) means the file declares material use.
    has_material = bool(scene.materials) or any(
        "mtllib" in warning or "usemtl" in warning
        for warning in scene.warnings
    )
    return {"vertex_count": str(vertices),
            "texcoord_count": str(len(scene.attrib.texcoords)),
            "normal_count": str(len(scene.attrib.normals)),
            "face_count": str(faces),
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
        "job": "obj-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
