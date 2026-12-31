"""Real job: export a folder of .svg images to a CSV inventory.

Wiring143: svgelements 1.9.6 (MIT, declared) is the SVG parsing
authority for element counting; the existing single exit
``src.common.xml_parse.parse_xml`` (lxml, BSD-3-Clause) remains
the fail-closed gate first (DOCTYPE/entity rejected, root must
be svg) so entity attacks never reach the domain parser.
Counts only:
shapes, text nodes, images, links. Text content, titles and
hrefs are never exported. Bad file recorded failed, never
aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List
from svgelements import SVG, Image, Shape, Text
from src.common.xml_parse import parse_xml, local_name
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 10 * 1024 * 1024
FIELDS = ["source", "shape_count", "text_count",
          "image_count", "link_count", "has_viewbox"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()




def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    root = parse_xml(raw)
    if local_name(root.tag) != "svg":
        raise ValueError("not svg")
    shapes = texts = images = links = 0
    for elem in SVG.parse(io.BytesIO(raw)).elements():
        if isinstance(elem, Shape):
            shapes += 1
        elif isinstance(elem, Text):
            texts += 1
        elif isinstance(elem, Image):
            images += 1
        if elem.values.get("tag") == "a":
            links += 1
    if shapes == 0 and texts == 0 and images == 0:
        raise ValueError("empty svg")
    return {"shape_count": str(shapes),
            "text_count": str(texts),
            "image_count": str(images),
            "link_count": str(links),
            "has_viewbox": "true" if root.get("viewBox") else "false"}


def export_svg_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".svg":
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
        "job": "svg-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
