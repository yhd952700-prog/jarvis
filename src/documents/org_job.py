"""Real job: export a folder of .org (Org-mode) files to CSV.

Wiring, not a new parser: structure counting with stdlib only (PSF).
Counts only: headlines by level, TODO/DONE, SCHEDULED/DEADLINE lines,
list items, tables, src blocks, links, title/author presence.
Headline text, tags, dates, link targets, code and body text are never
exported. Comment lines/blocks are stripped before counting.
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
    "headline1_count",
    "headline2_count",
    "headline3plus_count",
    "todo_count",
    "done_count",
    "scheduled_count",
    "deadline_count",
    "list_item_count",
    "table_count",
    "src_block_count",
    "link_count",
    "has_title",
    "has_author",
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


def _strip_comments(lines: List[str]) -> List[str]:
    out: List[str] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^#\+BEGIN_COMMENT\b", ln, re.I):
            i += 1
            while i < len(lines) and not re.match(r"^#\+END_COMMENT\b", lines[i], re.I):
                i += 1
            i += 1
            continue
        if re.match(r"^#(\s|$)", ln):
            i += 1
            continue
        out.append(ln)
        i += 1
    return out


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    lines = _strip_comments(text.splitlines())
    body = "\n".join(lines)

    def count(pat: str) -> str:
        return str(len(re.findall(pat, body, re.M | re.I)))

    h1 = count(r"^\*\s+\S")
    h2 = count(r"^\*\*\s+\S")
    h3 = count(r"^\*{3,}\s+\S")
    has_title = bool(re.search(r"^#\+TITLE:", body, re.M | re.I))
    if not (int(h1) or int(h2) or int(h3) or has_title):
        raise ValueError("not org")
    return {
        "headline1_count": h1,
        "headline2_count": h2,
        "headline3plus_count": h3,
        "todo_count": count(r"^\*+\s+TODO\b"),
        "done_count": count(r"^\*+\s+DONE\b"),
        "scheduled_count": count(r"^\s*SCHEDULED:"),
        "deadline_count": count(r"^\s*DEADLINE:"),
        "list_item_count": count(r"^\s*(?:[-+]|\d+[.)])\s+\S"),
        "table_count": count(r"^\s*\|[-+]+\|\s*$"),
        "src_block_count": count(r"^#\+BEGIN_SRC\b"),
        "link_count": count(r"\[\[[^\]]+\](?:\[[^\]]*\])?\]"),
        "has_title": "true" if has_title else "false",
        "has_author": "true" if re.search(r"^#\+AUTHOR:", body, re.M | re.I) else "false",
    }


def export_org_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".org":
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
        "job": "org-to-csv",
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
