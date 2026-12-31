"""Real job: export a folder of browser bookmark files to one CSV.

Wiring, not a new parser: Netscape bookmark HTML (the Chrome /
Firefox / Edge export format) is parsed with lxml.html (BSD-3-Clause,
already declared dependency, single HTML authority); the hand
hand state machine is deleted. Each bookmark becomes one CSV
row (title, url, folder path from nested ``<H3>``/``<DL>``,
add_date, source file); duplicate URLs keep the first copy and are
counted, never silently dropped. ``manifest.json`` beside the
output records per-file bookmarks and SHA-256. A file with no
bookmark links is recorded failed; it never aborts the folder and
never produces a fake row.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from lxml import html as lxml_html
from pathlib import Path
from typing import Any, Dict, List, Tuple
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
MAX_BOOKMARKS = 10000
FIELDS = ("title", "url", "folder", "add_date", "source")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _bookmark_rows(raw: bytes) -> List[Tuple[str, str, str, str]]:
    root = lxml_html.fromstring(raw.decode("utf-8-sig", errors="strict"))
    rows: List[Tuple[str, str, str, str]] = []
    for link in root.iter("a"):
        href = (link.get("href") or "").strip()
        if not href:
            continue
        folders = []
        for dl in link.iterancestors("dl"):
            # folder name is the <h3> in the <dt> that owns this <dl>
            name = ""
            # lxml.html keeps <dl> as sibling of the <dt> holding its
            # <h3> folder title (or nested inside that <dt> in some
            # exports); check both shapes.
            for holder in (dl.getprevious(), dl.getparent()):
                if holder is None or holder.tag != "dt":
                    continue
                for child in holder.iter("h3"):
                    name = child.text_content().strip()
                    break
                if name:
                    break
            if name:
                folders.append(name)
        folder = "/".join(reversed(folders))
        rows.append((link.text_content().strip(), href, folder,
                     (link.get("add_date") or "").strip()))
    return rows


def export_bookmarks_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every bookmark file in ``src_dir`` (.html/.htm) to ``out_file``."""
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries = []
    rows: List[Dict[str, str]] = []
    seen = set()
    converted = duplicates = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() not in (".html", ".htm"):
            skipped += 1
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("too large")
            raw = _read_bounded_bytes(path, MAX_BYTES)
            bookmark_rows = _bookmark_rows(raw)
            if not bookmark_rows:
                raise ValueError("no bookmark links")
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        file_kept = file_dup = 0
        for title, url, folder, add_date in bookmark_rows:
            if len(rows) >= MAX_BOOKMARKS:
                break
            if url in seen:
                duplicates += 1
                file_dup += 1
                continue
            seen.add(url)
            rows.append({"title": title, "url": url, "folder": folder,
                         "add_date": add_date, "source": rel})
            file_kept += 1
        entries.append({"source": rel, "status": "converted",
                        "bookmarks": file_kept, "duplicates": file_dup,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS))
    writer.writeheader()
    writer.writerows(rows)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "bookmarks-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "bookmarks": len(rows), "duplicates": duplicates,
        "failed": failed, "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
