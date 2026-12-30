"""Real job: export a folder of .mediawiki (MediaWiki wikitext) files to CSV.

Wiring, not a new parser: structure counting with stdlib only (PSF).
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
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List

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

    def count(pat: str) -> str:
        return str(len(re.findall(pat, text, re.M)))

    h1 = count(r"^=\s*[^=\n]+=\s*$")
    h2 = count(r"^==\s*[^=\n]+==\s*$")
    h3 = count(r"^={3,}\s*[^=\n]+={3,}\s*$")
    if not (int(h1) or int(h2) or int(h3)):
        raise ValueError("not mediawiki")
    bold = re.findall(r"'''[^'\n]+'''", text)
    no_bold = re.sub(r"'''[^'\n]+'''", "", text)
    return {
        "heading1_count": h1,
        "heading2_count": h2,
        "heading3plus_count": h3,
        "bullet_count": count(r"^\*+\s*\S"),
        "numbered_count": count(r"^#+\s*\S"),
        "table_count": count(r"^\{\|"),
        "bold_count": str(len(bold)),
        "italic_count": str(len(re.findall(r"''[^'\n]+''", no_bold))),
        "link_count": count(r"\[\[(?!(?:File|Image|Category|Media):)[^\]\n]+\]\]"),
        "file_count": count(r"\[\[(?:File|Image|Media):[^\]\n]+\]\]"),
        "external_link_count": count(r"(?<!\[)\[https?://[^\]\s]+"),
        "template_count": count(r"\{\{(?!\{)[^}\n]+\}\}"),
        "ref_count": count(r"<ref[\s>]"),
        "category_count": count(r"\[\[Category:[^\]\n]+\]\]"),
        "rule_count": count(r"^-{4,}\s*$"),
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
