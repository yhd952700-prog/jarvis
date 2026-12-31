"""Real job: export a folder of .mediawiki (MediaWiki wikitext) files to CSV.

Wiring, not a new parser: structure by mwparserfromhell (MIT); hand regex deleted.
Counts only: = headings =, bullet/numbered items, tables, bold/italic,
internal/file/external links, templates, refs, categories, rules, TOC flag.
Heading/paragraph/link/template/ref/category/body text is never exported.
Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
import mwparserfromhell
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
    "table_count",
    "bold_count",
    "italic_count",
    "link_count",
    "file_count",
    "external_link_count",
    "template_count",
    "ref_count",
    "category_count",
    "rule_count",
    "has_toc",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    wiki = mwparserfromhell.parse(text)
    headings = wiki.filter_headings()
    h1 = sum(1 for h in headings if h.level == 1)
    h2 = sum(1 for h in headings if h.level == 2)
    h3 = sum(1 for h in headings if h.level >= 3)
    if not (h1 or h2 or h3):
        raise ValueError("not mediawiki")
    tags = [str(t.tag) for t in wiki.filter_tags()]
    links = wiki.filter_wikilinks()

    def link_kind(prefixes) -> int:
        return sum(1 for link in links if str(link.title).strip().lower().startswith(prefixes))
    file_count = link_kind(("file:", "image:", "media:"))
    category_count = link_kind(("category:",))
    lines = text.splitlines()
    return {
        "heading1_count": str(h1),
        "heading2_count": str(h2),
        "heading3plus_count": str(h3),
        "bullet_count": str(sum(1 for ln in lines if ln.startswith("*") and ln.lstrip("*").strip())),
        "numbered_count": str(sum(1 for ln in lines if ln.startswith("#") and ln.lstrip("#").strip())),
        "table_count": str(sum(1 for ln in lines if ln.startswith("{|"))),
        "bold_count": str(tags.count("b")),
        "italic_count": str(tags.count("i")),
        "link_count": str(len(links) - file_count - category_count),
        "file_count": str(file_count),
        "external_link_count": str(len(wiki.filter_external_links())),
        "template_count": str(len(wiki.filter_templates())),
        "ref_count": str(tags.count("ref")),
        "category_count": str(category_count),
        "rule_count": str(tags.count("hr")),
        "has_toc": str("__TOC__" in text),
    }


def export_mediawiki_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".mediawiki":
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
        "job": "mediawiki-to-csv",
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
