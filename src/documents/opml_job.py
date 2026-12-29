"""Real job: export a folder of OPML subscription outlines to CSV.

Wiring, not a new parser: OPML files on disk are parsed directly via
the existing single exit ``src.common.xml_parse.parse_xml`` (lxml,
BSD-3-Clause, already declared, hardened: DOCTYPE/entities refused
fail-closed). No code copied, no new dependency. Every outline that
carries an ``xmlUrl`` becomes one CSV row (title, folder path,
xml_url, html_url, type, source file) in document order; folder
outlines only contribute their path. Rows dedupe by xml_url, first
wins, duplicates counted never silently dropped. ``manifest.json``
beside the output records per-file outlines and SHA-256. A file
that is not OPML or has no feed outline is recorded failed; it
never aborts the folder and never produces a fake row. Local files
only, no network.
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

from src.common.xml_parse import parse_xml

MAX_FILES = 500
MAX_OUTLINES = 100000
FIELDS = ("title", "folder", "xml_url", "html_url", "type", "source")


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


def _local(tag: Any) -> str:
    text = tag if isinstance(tag, str) else ""
    return text.rsplit("}", 1)[-1]


def _walk(elem: Any, folder: List[str], rel: str,
          rows: List[Dict[str, str]]) -> None:
    for child in elem:
        if _local(child.tag) != "outline":
            _walk(child, folder, rel, rows)
            continue
        title = (child.get("title") or child.get("text") or "").strip()
        xml_url = (child.get("xmlUrl") or "").strip()
        if xml_url:
            rows.append({
                "title": title,
                "folder": "/".join(folder),
                "xml_url": xml_url,
                "html_url": (child.get("htmlUrl") or "").strip(),
                "type": (child.get("type") or "").strip(),
                "source": rel,
            })
            _walk(child, folder, rel, rows)
        else:
            _walk(child, folder + ([title] if title else []), rel, rows)


def _rows(raw: bytes, rel: str) -> List[Dict[str, str]]:
    root = parse_xml(raw)
    if _local(root.tag) != "opml":
        raise ValueError("root is not OPML")
    rows: List[Dict[str, str]] = []
    _walk(root, [], rel, rows)
    if not rows:
        raise ValueError("OPML has no feed outlines")
    return rows


def export_opml_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every OPML file in ``src_dir`` to ``out_file`` (CSV)."""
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
        if path.suffix.lower() != ".opml":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            file_rows = _rows(raw, rel)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        kept = 0
        for row in file_rows:
            if row["xml_url"] in seen:
                duplicates += 1
                continue
            if len(rows) >= MAX_OUTLINES:
                break
            seen.add(row["xml_url"])
            rows.append(row)
            kept += 1
        entries.append({"source": rel, "status": "converted",
                        "outlines": kept,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS))
    writer.writeheader()
    writer.writerows(rows)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "opml-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "outlines": len(rows), "duplicates": duplicates,
        "failed": failed, "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
