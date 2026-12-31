"""Real job: export a folder of .typ (Typst) files to CSV.

Wiring129: hand line-type regex replaced by Pygments' Typst lexer
(BSD-2-Clause, already declared) via the code_highlight single
exit. Counts only: =/==/=== headings, - list items, + enum items,
#table, #figure, #link, $ math pairs, // comment lines. Heading/
link URL/label/image path/comment/body text is never exported.
Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "heading1_count",
    "heading2_count",
    "heading3_count",
    "list_count",
    "enum_count",
    "table_count",
    "figure_count",
    "link_count",
    "math_count",
    "comment_count",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _tokens(text: str):
    from src.common.code_highlight import tokenize_code

    # Single exit caps input at 200k chars; chunk at newlines so
    # heading/list lines stay whole across chunks.
    chunks, buf = [], ""
    for line in text.splitlines(keepends=True):
        if len(buf) + len(line) > 190_000 and buf:
            chunks.append(buf)
            buf = ""
        buf += line
    if buf:
        chunks.append(buf)
    out = []
    for chunk in chunks:
        toks = tokenize_code(chunk, "typst")
        if toks is None:
            raise ValueError("not typst")
        out.extend(toks)
    return out


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    counts = {k: 0 for k in FIELDS[1:]}
    math_marks = 0
    for kind, value in _tokens(text):
        if kind == "Token.Generic.Heading":
            level = len(value) - len(value.lstrip("="))
            if level == 1:
                counts["heading1_count"] += 1
            elif level == 2:
                counts["heading2_count"] += 1
            elif level >= 3:
                counts["heading3_count"] += 1
        elif kind == "Token.Punctuation" and value == "-":
            counts["list_count"] += 1
        elif kind == "Token.Punctuation" and value == "+":
            counts["enum_count"] += 1
        elif kind == "Token.Punctuation" and value == "$":
            math_marks += 1
        elif kind == "Token.Name.Function":
            if value == "#table":
                counts["table_count"] += 1
            elif value == "#figure":
                counts["figure_count"] += 1
            elif value == "#link":
                counts["link_count"] += 1
        elif kind == "Token.Comment.Single":
            counts["comment_count"] += 1
    counts["math_count"] = math_marks // 2
    if not (counts["heading1_count"] or counts["heading2_count"]
            or counts["heading3_count"]):
        raise ValueError("not typst")
    return {k: str(v) for k, v in counts.items()}


def export_typst_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".typ":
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
        "job": "typst-to-csv",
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
