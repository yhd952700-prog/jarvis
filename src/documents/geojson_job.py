"""Real job: export a folder of GeoJSON files to one CSV.

Wiring, not a new parser: GeoJSON files on disk are parsed directly
via the existing single exit ``src.common.json_codec`` (pydantic-core
MIT parsing / orjson serialization, already declared). No code
copied, no new dependency. Every Feature in a FeatureCollection
(or a bare Feature) becomes one CSV row (id, geometry_type, lon,
lat, name, properties as compact JSON, source file) in document
order; lon/lat are filled only for Point geometry, other geometry
types keep their type and full properties, never a fake coordinate.
``manifest.json`` beside the output records per-file features and
SHA-256. A file that is not GeoJSON or has no features is recorded
failed; it never aborts the folder and never produces a fake row.
Local files only, no network.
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

from src.common.json_codec import dumps_json, loads_json

MAX_FILES = 500
MAX_FEATURES = 100000
FIELDS = ("id", "geometry_type", "lon", "lat", "name",
          "properties", "source")
_SUFFIXES = (".geojson", ".json")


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


def _features(doc: Any) -> List[Dict[str, Any]]:
    if not isinstance(doc, dict):
        raise ValueError("root is not a GeoJSON object")
    kind = doc.get("type")
    if kind == "FeatureCollection":
        feats = doc.get("features")
        if not isinstance(feats, list) or not feats:
            raise ValueError("FeatureCollection has no features")
        return feats
    if kind == "Feature":
        return [doc]
    raise ValueError(f"not GeoJSON Feature/FeatureCollection: {kind!r}")


def _row(feat: Any, rel: str) -> Dict[str, str]:
    if not isinstance(feat, dict) or feat.get("type") != "Feature":
        raise ValueError("entry is not a GeoJSON Feature")
    geom = feat.get("geometry")
    props = feat.get("properties")
    if props is None:
        props = {}
    if not isinstance(props, dict):
        raise ValueError("properties is not an object")
    gtype = ""
    lon = lat = ""
    if geom is not None:
        if not isinstance(geom, dict) or not isinstance(
                geom.get("type"), str):
            raise ValueError("geometry has no type")
        gtype = geom["type"]
        if gtype == "Point":
            coords = geom.get("coordinates")
            if (not isinstance(coords, list) or len(coords) < 2
                    or not all(isinstance(c, (int, float))
                               and not isinstance(c, bool)
                               for c in coords[:2])):
                raise ValueError("Point coordinates invalid")
            lon, lat = repr(float(coords[0])), repr(float(coords[1]))
            # Trim a trailing .0 only when the source was integral-
            # looking; repr keeps full precision otherwise.
            lon = lon[:-2] if lon.endswith(".0") else lon
            lat = lat[:-2] if lat.endswith(".0") else lat
    name = props.get("name")
    return {
        "id": "" if feat.get("id") is None else str(feat["id"]),
        "geometry_type": gtype,
        "lon": lon, "lat": lat,
        "name": name if isinstance(name, str) else "",
        "properties": dumps_json(props),
        "source": rel,
    }


def export_geojson_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every GeoJSON file in ``src_dir`` to ``out_file`` (CSV)."""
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
        if path.suffix.lower() not in _SUFFIXES:
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            file_rows = [_row(f, rel) for f in _features(loads_json(raw))]
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        kept = 0
        for row in file_rows:
            if len(rows) >= MAX_FEATURES:
                break
            rows.append(row)
            kept += 1
        entries.append({"source": rel, "status": "converted",
                        "features": kept,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS))
    writer.writeheader()
    writer.writerows(rows)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "geojson-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "features": len(rows), "failed": failed, "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
