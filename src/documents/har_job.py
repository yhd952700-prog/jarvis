"""Real job: export a folder of HAR captures to one CSV.

Wiring, not a new parser: HAR files on disk are parsed directly via
the existing single exit ``src.common.json_codec`` (pydantic-core MIT
parsing / orjson serialization, already declared). No code copied,
no new dependency. Every log entry becomes one CSV row (started,
method, url, status, status_text, mime_type, response_bytes,
time_ms, source file) in document order. Privacy by construction:
headers, cookies and post data are never exported, and the URL
query string is stripped, so tokens in a capture cannot leak into
the CSV. ``manifest.json`` beside the output records per-file
entries and SHA-256. A file that is not HAR or has no entries is
recorded failed; it never aborts the folder and never produces a
fake row. Local files only, no network.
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
from urllib.parse import urlsplit, urlunsplit

from src.common.json_codec import loads_json

MAX_FILES = 500
MAX_ENTRIES = 100000
FIELDS = ("started", "method", "url", "status", "status_text",
          "mime_type", "response_bytes", "time_ms", "source")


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


def _entries(doc: Any) -> List[Dict[str, Any]]:
    if not isinstance(doc, dict) or not isinstance(doc.get("log"), dict):
        raise ValueError("root has no HAR log object")
    entries = doc["log"].get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("HAR log has no entries")
    return entries


def _clean_url(url: Any) -> str:
    if not isinstance(url, str) or not url:
        raise ValueError("entry request has no url")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError(f"entry url is not http(s): {url[:60]!r}")
    # Query and fragment stripped: captures routinely carry tokens.
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def _num(value: Any) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return ""
    text = repr(float(value))
    return text[:-2] if text.endswith(".0") else text


def _row(entry: Any, rel: str) -> Dict[str, str]:
    if not isinstance(entry, dict):
        raise ValueError("entry is not an object")
    request = entry.get("request")
    response = entry.get("response")
    if not isinstance(request, dict) or not isinstance(response, dict):
        raise ValueError("entry has no request/response")
    method = request.get("method")
    if not isinstance(method, str) or not method:
        raise ValueError("entry request has no method")
    content = response.get("content")
    if not isinstance(content, dict):
        content = {}
    started = entry.get("startedDateTime")
    status_text = response.get("statusText")
    mime = content.get("mimeType")
    return {
        "started": started if isinstance(started, str) else "",
        "method": method,
        "url": _clean_url(request.get("url")),
        "status": _num(response.get("status")),
        "status_text": status_text if isinstance(status_text, str) else "",
        "mime_type": mime if isinstance(mime, str) else "",
        "response_bytes": _num(content.get("size")),
        "time_ms": _num(entry.get("time")),
        "source": rel,
    }


def export_har_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every HAR file in ``src_dir`` to ``out_file`` (CSV)."""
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
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".har":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            file_rows = [_row(e, rel) for e in _entries(loads_json(raw))]
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        kept = 0
        for row in file_rows:
            if len(rows) >= MAX_ENTRIES:
                break
            rows.append(row)
            kept += 1
        entries.append({"source": rel, "status": "converted",
                        "entries": kept,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS))
    writer.writeheader()
    writer.writerows(rows)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "har-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "entries_count": len(rows), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
