"""Real job: export a folder of .dxf (ASCII CAD drawing) files to CSV.

Wiring140: hand group-code pair counting replaced by ezdxf 1.4.5
(MIT) lldxf.tags.text2tags upstream tag parsing; recover.read is
strict on incomplete LWPOLYLINE and breaks the counting contract.
Counts only: entities, lines, circles, polylines, texts. Layer names,
text values and coordinates are never exported. Bad file recorded
failed, never aborts. Local only.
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
FIELDS = ["source", "entity_count", "line_count", "circle_count",
          "polyline_count", "text_count", "has_entities"]
_ENTITY_TYPES = {"LINE", "CIRCLE", "LWPOLYLINE", "POLYLINE", "TEXT", "MTEXT",
                 "ARC", "POINT", "INSERT", "DIMENSION", "HATCH", "ELLIPSE",
                 "SPLINE", "3DFACE", "SOLID", "VIEWPORT"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    from ezdxf.lldxf.tags import text2tags
    try:
        tags = [(tag.code, str(tag.value).strip())
                for tag in text2tags(text)]
    except Exception as exc:
        raise ValueError("not dxf") from exc
    if len(tags) < 2 or tags[0] != (0, "SECTION") or tags[-1] != (0, "EOF"):
        raise ValueError("not dxf")
    in_entities = False
    entities = line_c = circle_c = polyline_c = text_c = 0
    for idx, (code, value) in enumerate(tags):
        if code == 2 and value == "ENTITIES" and idx > 0 and tags[idx - 1] == (0, "SECTION"):
            in_entities = True
            continue
        if in_entities and (code, value) == (0, "ENDSEC"):
            in_entities = False
            continue
        if in_entities and code == 0 and value in _ENTITY_TYPES:
            entities += 1
            if value == "LINE":
                line_c += 1
            elif value == "CIRCLE":
                circle_c += 1
            elif value in ("LWPOLYLINE", "POLYLINE"):
                polyline_c += 1
            elif value in ("TEXT", "MTEXT"):
                text_c += 1
    return {"entity_count": str(entities), "line_count": str(line_c),
            "circle_count": str(circle_c), "polyline_count": str(polyline_c),
            "text_count": str(text_c),
            "has_entities": "true" if entities else "false"}


def export_dxf_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".dxf":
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
        "job": "dxf-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
