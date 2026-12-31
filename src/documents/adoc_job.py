"""Real job: export a folder of .adoc (AsciiDoc) files to CSV.

Wiring, not a new parser: all2md 1.21 (MIT, declared in pyproject)
AsciiDoc AST is the single parsing authority; hand regex structure
counting deleted wiring133. Counts only: title/section/subsection
headings, list items, table and code blocks, link/image macros, toc
presence. Heading text, link targets, image paths and body text are
never exported. Bad file recorded failed, never aborts. Local only.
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
    "title_count",
    "section_count",
    "subsection_count",
    "list_item_count",
    "table_count",
    "code_block_count",
    "link_count",
    "image_count",
    "has_toc",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    from all2md import to_ast

    document = to_ast(text.encode("utf-8"), source_format="asciidoc")
    counts = {"title": 0, "section": 0, "subsection": 0, "list_item": 0,
              "table": 0, "code_block": 0, "link": 0, "image": 0}
    kinds = {"ListItem": "list_item", "Table": "table",
             "CodeBlock": "code_block", "Link": "link", "Image": "image"}
    stack: List[Any] = [document]
    seen = set()
    while stack:
        node = stack.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))
        kind = type(node).__name__
        if kind == "Heading":
            level = getattr(node, "level", 0)
            if level == 1:
                counts["title"] += 1
            elif level == 2:
                counts["section"] += 1
            elif level == 3:
                counts["subsection"] += 1
        elif kind in kinds:
            counts[kinds[kind]] += 1
        if isinstance(node, (list, tuple)):
            stack.extend(node)
        elif hasattr(node, "__dict__"):
            stack.extend(
                value for key, value in vars(node).items()
                if key not in ("metadata", "source_location")
            )
    metadata = getattr(document, "metadata", {}) or {}
    attrs = {key for key in metadata
             if key not in ("confidence", "source_path")}
    if not (counts["title"] or counts["section"] or counts["subsection"]
            or attrs):
        raise ValueError("not adoc")
    return {
        "title_count": str(counts["title"]),
        "section_count": str(counts["section"]),
        "subsection_count": str(counts["subsection"]),
        "list_item_count": str(counts["list_item"]),
        "table_count": str(counts["table"]),
        "code_block_count": str(counts["code_block"]),
        "link_count": str(counts["link"]),
        "image_count": str(counts["image"]),
        "has_toc": "true" if "toc" in metadata else "false",
    }


def export_adoc_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".adoc":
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
        "job": "adoc-to-csv",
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
