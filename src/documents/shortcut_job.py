"""Real job: export a folder of web shortcuts to a CSV inventory.

Wiring, not a new parser: ``.url`` files are parsed directly via
stdlib ``configparser`` and ``.webloc`` files via stdlib
``plistlib`` (PSF licence). No code copied, no new dependency, no
self-built INI/plist parser. Every shortcut becomes one CSV row
(source/scheme/host/path); ``manifest.json`` beside the output
records per-file status and SHA-256. Query strings, fragments and
userinfo are never exported, so tokens embedded in a shortcut URL
cannot reach the CSV. A bad file is recorded failed; it never
aborts the folder and never produces a fake row. Local files only,
no network.
"""
from __future__ import annotations

import configparser
import csv
import hashlib
import io
import json
import os
import plistlib
import tempfile
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlsplit

MAX_FILES = 500
SUFFIXES = {".url", ".webloc"}
FIELDS = ["source", "scheme", "host", "path"]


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


def _shortcut(raw: bytes, suffix: str) -> Dict[str, Any]:
    if suffix == ".webloc":
        url = plistlib.loads(raw).get("URL", "")
    else:
        parser = configparser.ConfigParser(interpolation=None)
        parser.read_string(raw.decode("utf-8-sig", errors="strict"))
        url = parser.get("InternetShortcut", "URL", fallback="")
    if not isinstance(url, str) or not url.strip():
        raise ValueError("no URL found")
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("URL is not http(s) with a host")
    return {"scheme": parts.scheme, "host": parts.hostname,
            "path": parts.path or "/"}


def export_shortcut_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every web shortcut in ``src_dir`` inventory to CSV."""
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
    records: List[Dict[str, Any]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        suffix = path.suffix.lower()
        if suffix not in SUFFIXES:
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            row = _shortcut(raw, suffix)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        record = {"source": rel}
        record.update(row)
        records.append(record)
        entries.append({"source": rel, "status": "converted",
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "shortcut-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "shortcuts": len(records), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
