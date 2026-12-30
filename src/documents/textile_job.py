"""Real job: export a folder of .textile (Textile markup) files to CSV.

Wiring, not a new parser: structure counting via textile 4.0.8 (BSD-3-Clause), sole authority.
Counts only: headings by level, paragraphs, blockquotes, code blocks,
list items, table headers, links, images, footnotes.
Heading/paragraph/link/image/code/body text is never exported.
Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
from html.parser import HTMLParser

import textile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "heading1_count",
    "heading2_count",
    "heading3plus_count",
    "paragraph_count",
    "blockquote_count",
    "code_block_count",
    "list_item_count",
    "table_header_count",
    "link_count",
    "image_count",
    "footnote_count",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


from src.common.atomic_write import atomic_write_bytes as _atomic_write


class _Counter(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.stack = []
        self.para = self.footnote = self.header_rows = 0
        self._row_has_th = False

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "p" and "blockquote" not in self.stack:
            if dict(attrs).get("class") == "footnote":
                self.footnote += 1
            else:
                self.para += 1
        if tag == "tr":
            self._row_has_th = False
        if tag == "th":
            self._row_has_th = True
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "tr" and self._row_has_th:
            self.header_rows += 1
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    markers = ("h1.", "h2.", "h3.", "h4.", "h5.", "h6.", "p.", "bq.", "bc.")
    if not any(line.startswith(markers) for line in text.splitlines()):
        raise ValueError("not textile")
    counter = _Counter()
    counter.feed(textile.textile(text))
    t = counter.tags
    return {
        "heading1_count": str(t.count("h1")),
        "heading2_count": str(t.count("h2")),
        "heading3plus_count": str(sum(t.count(f"h{i}") for i in range(3, 7))),
        "paragraph_count": str(counter.para),
        "blockquote_count": str(t.count("blockquote")),
        "code_block_count": str(t.count("pre")),
        "list_item_count": str(t.count("li")),
        "table_header_count": str(counter.header_rows),
        "link_count": str(t.count("a")),
        "image_count": str(t.count("img")),
        "footnote_count": str(counter.footnote),
    }

def export_textile_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".textile":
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
        "job": "textile-to-csv",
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
