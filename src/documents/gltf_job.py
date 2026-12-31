"""Real job: export a folder of .gltf (glTF 2.0 JSON) 3D files to CSV.

Wiring, not a new parser: parsed via pygltflib (MIT licence), the
single glTF parsing authority; hand JSON counting deleted wiring125.
Counts only: meshes, materials, nodes, animations, scene presence.
Mesh/material/node/animation names, generator and buffer/image URIs
are never exported. Bad file recorded failed, never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
import warnings
from pathlib import Path
from typing import Any, Dict, List

from pygltflib import GLTF2
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "mesh_count", "material_count", "node_count",
          "animation_count", "has_scene"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        doc = GLTF2.from_json(raw.decode("utf-8"))
    if doc.asset is None or not doc.asset.version:
        raise ValueError("not gltf")
    meshes = len(doc.meshes or [])
    nodes = len(doc.nodes or [])
    if meshes + nodes == 0:
        raise ValueError("empty gltf")
    return {"mesh_count": str(meshes),
            "material_count": str(len(doc.materials or [])),
            "node_count": str(nodes),
            "animation_count": str(len(doc.animations or [])),
            "has_scene": "true" if doc.scenes else "false"}


def export_gltf_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".gltf":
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
        "job": "gltf-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
