"""Real job: export a folder of RSS/Atom feed files to one CSV.

Wiring, not a new parser: feed files saved on disk (.rss/.atom/.xml)
are parsed directly with feedparser (BSD-2-Clause, already declared
in pyproject and NOTICE; no code copied, no new dependency). Each
entry becomes one CSV row (feed_title, title, link, published,
summary, entry_id, source file); duplicate entry ids (falling back
to link) keep the first copy and are counted, never silently
dropped. ``manifest.json`` beside the output records per-file
entries and SHA-256. A file with no feed entries is recorded
failed; it never aborts the folder and never produces a fake row.
Local files only: nothing is fetched from the network.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_ENTRIES = 10000
FIELDS = ("feed_title", "title", "link", "published", "summary",
          "entry_id", "source")
_SUFFIXES = (".rss", ".atom", ".xml")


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


def export_feeds_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every feed file in ``src_dir`` to ``out_file`` (CSV)."""
    import feedparser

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
    entries: List[Dict[str, Any]] = []
    rows: List[Dict[str, str]] = []
    seen = set()
    converted = duplicates = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() not in _SUFFIXES:
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            parsed = feedparser.parse(raw)
            feed_entries = list(getattr(parsed, "entries", []) or [])
            if not feed_entries:
                raise ValueError("no feed entries")
            feed_title = str(getattr(parsed.feed, "title", "") or "")
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        file_kept = file_dup = 0
        for entry in feed_entries:
            if len(rows) >= MAX_ENTRIES:
                break
            entry_id = str(entry.get("id", "") or "")
            link = str(entry.get("link", "") or "")
            key = entry_id or link
            if key and key in seen:
                duplicates += 1
                file_dup += 1
                continue
            if key:
                seen.add(key)
            rows.append({
                "feed_title": feed_title,
                "title": str(entry.get("title", "") or ""),
                "link": link,
                "published": str(entry.get("published", "")
                                 or entry.get("updated", "") or ""),
                "summary": str(entry.get("summary", "") or ""),
                "entry_id": entry_id,
                "source": rel,
            })
            file_kept += 1
        entries.append({"source": rel, "status": "converted",
                        "feed_title": feed_title,
                        "entries": file_kept, "duplicates": file_dup,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS))
    writer.writeheader()
    writer.writerows(rows)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "feeds-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "entries_count": len(rows), "duplicates": duplicates,
        "failed": failed, "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
