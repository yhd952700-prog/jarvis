"""Real job: export a folder of browser bookmark files to one CSV.

Wiring, not a new parser: Netscape bookmark HTML (the Chrome /
Firefox / Edge export format) is parsed directly with the Python
standard library ``html.parser`` (PSF License, ships with CPython;
no code copied, no new dependency). Each bookmark becomes one CSV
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
import os
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MAX_FILES = 500
MAX_BOOKMARKS = 10000
FIELDS = ("title", "url", "folder", "add_date", "source")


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


class _BookmarkParser(HTMLParser):
    """Collect (title, url, folder, add_date) from Netscape exports."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: List[Tuple[str, str, str, str]] = []
        self._stack: List[str] = []
        self._pending_folder: Optional[str] = None
        self._capture: Optional[str] = None  # "h3" or "a"
        self._text: List[str] = []
        self._href = ""
        self._add_date = ""

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        attr = {k.lower(): (v or "") for k, v in attrs}
        if tag == "dl":
            self._stack.append(self._pending_folder or "")
            self._pending_folder = None
        elif tag == "h3":
            self._capture, self._text = "h3", []
        elif tag == "a" and attr.get("href", "").strip():
            self._capture, self._text = "a", []
            self._href = attr["href"].strip()
            self._add_date = attr.get("add_date", "").strip()

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "dl" and self._stack:
            self._stack.pop()
        elif tag == "h3" and self._capture == "h3":
            self._pending_folder = "".join(self._text).strip()
            self._capture = None
        elif tag == "a" and self._capture == "a":
            folder = "/".join(part for part in self._stack if part)
            self.rows.append(("".join(self._text).strip(), self._href,
                              folder, self._add_date))
            self._capture = None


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
        raw = path.read_bytes()
        try:
            parser = _BookmarkParser()
            parser.feed(raw.decode("utf-8-sig", errors="strict"))
            parser.close()
            if not parser.rows:
                raise ValueError("no bookmark links")
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        file_kept = file_dup = 0
        for title, url, folder, add_date in parser.rows:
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
