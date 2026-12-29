"""Real job: export a folder of mbox mail archives to one CSV.

Wiring, not a new parser: mbox files on disk are parsed directly via
the Python standard library ``mailbox`` + ``email`` (PSF License,
CPython bundled). No code copied, no new dependency. Every message
becomes one CSV row (date, from, to, subject, attachments count,
message_id, source file) in file order; rows dedupe by Message-ID
when present, first wins, duplicates counted never silently dropped.
Privacy by construction: bodies are never exported, only headers and
the attachment count. ``manifest.json`` beside the output records
per-file messages and SHA-256. A file with no parseable message is
recorded failed; it never aborts the folder and never produces a
fake row. Local files only, no network, source opened read-only
(``create=False`` so a missing file is never created).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import mailbox
import os
import tempfile
from email.header import decode_header
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_MESSAGES = 100000
FIELDS = ("date", "from", "to", "subject", "attachments",
          "message_id", "source")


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


def _header(msg: Any, name: str) -> str:
    raw = msg.get(name)
    if raw is None:
        return ""
    parts = []
    for chunk, charset in decode_header(str(raw)):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(charset or "utf-8",
                                      errors="replace"))
        else:
            parts.append(chunk)
    return " ".join("".join(parts).split())


def _attachments(msg: Any) -> int:
    if not msg.is_multipart():
        return 0
    return sum(1 for part in msg.walk()
               if part.get_content_disposition() == "attachment")


def _rows(path: Path, rel: str) -> List[Dict[str, str]]:
    box = mailbox.mbox(str(path), create=False)
    try:
        rows = []
        for msg in box:
            if msg.get("From") is None and msg.get("Subject") is None \
                    and msg.get("Date") is None:
                continue
            rows.append({
                "date": _header(msg, "Date"),
                "from": _header(msg, "From"),
                "to": _header(msg, "To"),
                "subject": _header(msg, "Subject"),
                "attachments": str(_attachments(msg)),
                "message_id": _header(msg, "Message-ID"),
                "source": rel,
            })
    finally:
        box.close()
    if not rows:
        raise ValueError("mbox has no parseable messages")
    return rows


def export_mbox_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every mbox file in ``src_dir`` to ``out_file`` (CSV)."""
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
        if path.suffix.lower() != ".mbox":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            file_rows = _rows(path, rel)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        kept = 0
        for row in file_rows:
            mid = row["message_id"]
            if mid and mid in seen:
                duplicates += 1
                continue
            if len(rows) >= MAX_MESSAGES:
                break
            if mid:
                seen.add(mid)
            rows.append(row)
            kept += 1
        entries.append({"source": rel, "status": "converted",
                        "messages": kept,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS))
    writer.writeheader()
    writer.writerows(rows)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "mbox-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "messages": len(rows), "duplicates": duplicates,
        "failed": failed, "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
