"""Real job: export a folder of .off (Object File Format 3D) to CSV.

Wiring, not a new parser: header/count validation via stdlib (PSF).
Counts only: vertices, faces, edges, triangle/quad faces, colour flag.
Comments, coordinates and colours are never exported. Bad file
recorded failed, never aborts. Local only.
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
FIELDS = ["source", "vertex_count", "face_count", "edge_count",
          "triangle_face_count", "quad_face_count", "has_color"]
_HEADERS = {"OFF": False, "COFF": True, "NOFF": False, "NCOFF": True,
            "STOFF": False, "STCOFF": True, "CNOFF": True}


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
    lines = []
    for ln in text.splitlines():
        ln = ln.split("#", 1)[0].strip()
        if ln:
            lines.append(ln)
    if len(lines) < 2 or lines[0] not in _HEADERS:
        raise ValueError("not off")
    counts = lines[1].split()
    if len(counts) != 3:
        raise ValueError("not off")
    nv, nf, ne = (int(c) for c in counts)
    if nv < 0 or nf < 0 or ne < 0 or len(lines) != 2 + nv + nf:
        raise ValueError("not off")
    for ln in lines[2:2 + nv]:
        parts = ln.split()
        if len(parts) < 3:
            raise ValueError("not off")
        for p in parts[:3]:
            float(p)
    tri = quad = 0
    for ln in lines[2 + nv:]:
        parts = ln.split()
        n = int(parts[0])
        if n < 3 or len(parts) < 1 + n:
            raise ValueError("not off")
        for p in parts[1:1 + n]:
            if not 0 <= int(p) < nv:
                raise ValueError("not off")
        if n == 3:
            tri += 1
        elif n == 4:
            quad += 1
    return {"vertex_count": str(nv), "face_count": str(nf),
            "edge_count": str(ne), "triangle_face_count": str(tri),
            "quad_face_count": str(quad),
            "has_color": "true" if _HEADERS[lines[0]] else "false"}


def export_off_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".off":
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
        "job": "off-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
