"""Real job: export a folder of GPX track files to one CSV.

Wiring, not a new parser: GPX files on disk are parsed directly via
the existing single exit ``src.common.xml_parse.parse_xml`` (lxml,
BSD-3-Clause, already declared; hardened parser, DOCTYPE/entity
rejected fail-closed). No code copied, no new dependency. Every
waypoint / track point / route point becomes one CSV row (kind,
track, name, lat, lon, ele, time, source file) in document order;
namespace prefixes are ignored by local name so GPX 1.0/1.1 both
work. ``manifest.json`` beside the output records per-file points
and SHA-256. A file with no points is recorded failed; it never
aborts the folder and never produces a fake row. Local files only.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.xml_parse import parse_xml

MAX_FILES = 500
MAX_POINTS = 100000
FIELDS = ("kind", "track", "name", "lat", "lon", "ele", "time", "source")
_POINT_KINDS = ("wpt", "trkpt", "rtept")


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


def _child_text(elem: Any, name: str) -> str:
    for child in elem:
        if _local(child.tag) == name:
            return (child.text or "").strip()
    return ""


def _track_name(elem: Any, parents: Dict[int, Any]) -> str:
    node: Optional[Any] = parents.get(id(elem))
    while node is not None:
        if _local(node.tag) in ("trk", "rte"):
            return _child_text(node, "name")
        node = parents.get(id(node))
    return ""


def export_gpx_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every GPX file in ``src_dir`` to ``out_file`` (CSV)."""
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries: List[Dict[str, Any]] = []
    rows: List[Dict[str, str]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".gpx":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            root = parse_xml(raw)
            if _local(root.tag) != "gpx":
                raise ValueError("root element is not gpx")
            parents = {id(c): p for p in root.iter() for c in p}
            points = [e for e in root.iter() if _local(e.tag) in _POINT_KINDS]
            if not points:
                raise ValueError("no gpx points")
            file_rows = []
            for elem in points:
                lat = elem.get("lat") or ""
                lon = elem.get("lon") or ""
                # invalid coords fail the file
                float(lat)
                float(lon)
                file_rows.append({
                    "kind": _local(elem.tag),
                    "track": _track_name(elem, parents),
                    "name": _child_text(elem, "name"),
                    "lat": lat, "lon": lon,
                    "ele": _child_text(elem, "ele"),
                    "time": _child_text(elem, "time"),
                    "source": rel,
                })
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        kept = 0
        for row in file_rows:
            if len(rows) >= MAX_POINTS:
                break
            rows.append(row)
            kept += 1
        entries.append({"source": rel, "status": "converted",
                        "points": kept,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS))
    writer.writeheader()
    writer.writerows(rows)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "gpx-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "points": len(rows), "failed": failed, "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
