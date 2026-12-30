"""Real job: export a folder of .iges/.igs (IGES CAD exchange) to CSV.

Wiring, not a new parser: fixed-column section/entity counts via
stdlib (PSF). Counts only: entities, distinct types, line entities
(type 110), rational B-spline entities (type 126). Start/global
values, names and coordinates are never exported. Bad file recorded
failed, never aborts. Local only.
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
FIELDS = ["source", "entity_count", "type_count",
          "line_entity_count", "spline_entity_count", "has_terminate"]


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
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise ValueError("not iges")
    sections: List[str] = []
    types: List[int] = []
    for ln in lines:
        if len(ln) < 73 or ln[72] not in "SGDPT":
            raise ValueError("not iges")
        sections.append(ln[72])
    if sections[-1] != "T" or "G" not in sections or "D" not in sections:
        raise ValueError("not iges")
    d_lines = [ln for ln, s in zip(lines, sections) if s == "D"]
    if len(d_lines) % 2:
        raise ValueError("not iges")
    for ln in d_lines[::2]:
        types.append(int(ln[:8]))
    return {"entity_count": str(len(types)),
            "type_count": str(len(set(types))),
            "line_entity_count": str(types.count(110)),
            "spline_entity_count": str(types.count(126)),
            "has_terminate": "true"}


def export_iges_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() not in (".iges", ".igs"):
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
        "job": "iges-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
