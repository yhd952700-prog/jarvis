"""Real job: export a folder of .x3d (X3D) 3D files to a CSV inventory.

Wiring, not a new parser: parsed via existing single exit
``src.common.xml_parse.parse_xml`` (lxml, BSD-3-Clause, already
declared; DOCTYPE/entity rejected fail-closed). Counts only:
shapes, primitive geometries, transforms, scene/material presence.
Titles, descriptions, coordinates, colours and sizes are never
exported. Bad file recorded failed, never aborts. Local only.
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
from src.common.xml_parse import parse_xml

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "shape_count", "geometry_count", "transform_count", "has_scene", "has_material"]
_GEOMETRY = {
    "Box",
    "Sphere",
    "Cone",
    "Cylinder",
    "IndexedFaceSet",
    "IndexedLineSet",
    "PointSet",
    "ElevationGrid",
    "Extrusion",
    "Text",
    "NurbsSurface",
    "TriangleSet",
    "QuadSet",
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


def _local(tag: Any) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    root = parse_xml(raw)
    if _local(root.tag) != "X3D":
        raise ValueError("not x3d")
    shapes = geometries = transforms = 0
    has_scene = has_material = False
    for elem in root.iter():
        name = _local(elem.tag)
        if name == "Shape":
            shapes += 1
        elif name in _GEOMETRY:
            geometries += 1
        elif name == "Transform":
            transforms += 1
        elif name == "Scene":
            has_scene = True
        elif name == "Material":
            has_material = True
    if shapes + geometries == 0:
        raise ValueError("empty x3d")
    return {
        "shape_count": str(shapes),
        "geometry_count": str(geometries),
        "transform_count": str(transforms),
        "has_scene": "true" if has_scene else "false",
        "has_material": "true" if has_material else "false",
    }


def export_x3d_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".x3d":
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
        "job": "x3d-to-csv",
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
