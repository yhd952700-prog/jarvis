"""Real job: export a folder of .creole (WikiCreole) files to CSV.

Wiring, not a new parser: creoleparser (MIT, declared in pyproject)
renders the document and lxml.html (BSD-3-Clause, already declared)
counts the rendered structure. Counts only: headings, bullet/numbered
items, table rows, bold/italic, links, images, nowiki blocks, rules.
Heading/paragraph/link/image/code/body text is never exported.
Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
from creoleparser import text2html
from lxml import html as lxml_html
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
    "heading3plus_count",
    "bullet_count",
    "numbered_count",
    "table_row_count",
    "bold_count",
    "italic_count",
    "link_count",
    "image_count",
    "nowiki_count",
    "rule_count",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    doc = lxml_html.fromstring(text2html(text))

    def count(xpath: str) -> int:
        return len(doc.xpath(xpath))

    h1 = count("//h1")
    h2 = count("//h2")
    h3 = sum(count(f"//h{level}") for level in range(3, 7))
    if not (h1 or h2 or h3):
        raise ValueError("not creole")
    return {
        "heading1_count": str(h1),
        "heading2_count": str(h2),
        "heading3plus_count": str(h3),
        "bullet_count": str(count("//ul/li")),
        "numbered_count": str(count("//ol/li")),
        "table_row_count": str(count("//tr")),
        "bold_count": str(count("//strong")),
        "italic_count": str(count("//em")),
        "link_count": str(count("//a")),
        "image_count": str(count("//img")),
        "nowiki_count": str(count("//pre")),
        "rule_count": str(count("//hr")),
    }


def export_creole_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".creole":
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
        "job": "creole-to-csv",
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
