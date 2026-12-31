"""Real job: export a folder of .step/.stp (ISO 10303 CAD exchange) to CSV.

Wiring139: hand entity regex replaced by pygments-step 0.3.0
(MIT) StepFileLexer token counts; Pygments already declared. Counts
only: entities, distinct types, cartesian points, advanced faces.
Header values, names and coordinates are never exported. Bad file
recorded failed, never aborts. Local only.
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
FIELDS = ["source", "entity_count", "type_count",
          "cartesian_point_count", "advanced_face_count", "has_data"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    from pygments.token import Token
    from pygments_step import StepFileLexer
    tokens = [(t, v) for t, v in StepFileLexer().get_tokens(text)
              if v.strip()]
    if not tokens or tokens[0] != (Token.Keyword.Namespace, "ISO-10303-21"):
        raise ValueError("not step")
    if tokens[-2:] != [(Token.Keyword.Namespace, "END-ISO-10303-21"),
                       (Token.Punctuation, ";")]:
        raise ValueError("not step")
    keywords = [v for t, v in tokens if t is Token.Keyword.Reserved]
    if "HEADER" not in keywords or "DATA" not in keywords:
        raise ValueError("not step")
    if keywords.index("HEADER") > keywords.index("DATA"):
        raise ValueError("not step")
    types: List[str] = []
    in_data = False
    for tok, val in tokens:
        if tok is Token.Keyword.Reserved and val == "DATA":
            in_data = True
        elif in_data and tok is Token.Keyword.Reserved and val == "ENDSEC":
            in_data = False
        elif in_data and tok is Token.Name.Class:
            types.append(val)
    return {"entity_count": str(len(types)),
            "type_count": str(len(set(types))),
            "cartesian_point_count": str(types.count("CARTESIAN_POINT")),
            "advanced_face_count": str(types.count("ADVANCED_FACE")),
            "has_data": "true" if types else "false"}


def export_step_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() not in (".step", ".stp"):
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
        "job": "step-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
