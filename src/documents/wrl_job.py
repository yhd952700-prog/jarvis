"""Real job: export a folder of .wrl (VRML97) 3D files to a CSV inventory.

Wiring, not a new parser: header check plus node-token counting with
stdlib only (PSF), comments and quoted strings stripped first so
titles/descriptions never inflate counts. Counts only: shapes,
geometries, transforms, material/viewpoint presence. Titles,
descriptions, coordinates, colours and sizes are never exported.
Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "shape_count",
    "geometry_count",
    "transform_count",
    "has_material",
    "has_viewpoint",
]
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


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    lines = text.splitlines()
    if not lines or not re.match(r"#VRML\s+V[12]\.0\b", lines[0].strip()):
        raise ValueError("not wrl")
    body = "\n".join(lines[1:])
    body = re.sub(r'"(?:\\.|[^"\\])*"', '""', body)
    body = re.sub(r"#[^\n]*", "", body)
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", body)
    shapes = tokens.count("Shape")
    geometries = sum(tokens.count(g) for g in _GEOMETRY)
    transforms = tokens.count("Transform")
    if shapes + geometries == 0:
        raise ValueError("empty wrl")
    return {
        "shape_count": str(shapes),
        "geometry_count": str(geometries),
        "transform_count": str(transforms),
        "has_material": "true" if "Material" in tokens else "false",
        "has_viewpoint": "true" if "Viewpoint" in tokens else "false",
    }


def export_wrl_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".wrl":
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
        "job": "wrl-to-csv",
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
