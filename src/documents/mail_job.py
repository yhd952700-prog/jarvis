"""Real job: export a folder of email (.eml) messages to one CSV.

Wiring, not a new parser: message parsing goes directly through the
Python standard library ``email`` package (PSF License, ships with
CPython; no code copied, no new dependency), CSV writing through the
standard library. Each message becomes one row (date, from, to,
subject, attachment count, body snippet, message-id, source file);
``manifest.json`` beside the output records per-file SHA-256 so
delivery can be verified byte for byte. A corrupt .eml (no usable
headers) is recorded failed; it never aborts the folder and never
produces a fake row. Attachments are counted, never extracted.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
SNIPPET_CHARS = 200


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
    value = msg.get(name)
    return str(value).strip() if value is not None else ""


def _date(msg: Any) -> str:
    raw = _header(msg, "Date")
    if not raw:
        return ""
    try:
        return parsedate_to_datetime(raw).isoformat()
    except (TypeError, ValueError):
        return raw


def _snippet_and_attachments(msg: Any) -> tuple:
    attachments = 0
    text = ""
    for part in msg.walk():
        if part.get_content_disposition() == "attachment":
            attachments += 1
            continue
        if not text and part.get_content_type() == "text/plain":
            try:
                text = part.get_content()
            except Exception:
                payload = part.get_payload(decode=True) or b""
                text = payload.decode("utf-8", "replace")
    snippet = " ".join(str(text).split())[:SNIPPET_CHARS]
    return snippet, attachments


def export_mail_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every .eml message in ``src_dir`` (recursive) to ``out_file`` CSV."""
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
    rows: List[List[str]] = []
    converted = messages = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".eml":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            msg = BytesParser(policy=policy.default).parsebytes(raw)
            if not any(_header(msg, h) for h in ("From", "Subject", "Date")):
                raise ValueError("no usable mail headers")
            snippet, attachments = _snippet_and_attachments(msg)
            row = [_date(msg), _header(msg, "From"), _header(msg, "To"),
                   _header(msg, "Subject"), str(attachments), snippet,
                   _header(msg, "Message-ID"), rel]
        except Exception as exc:  # corrupt mail: record, never abort folder
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        messages += 1
        rows.append(row)
        entries.append({"source": rel, "status": "converted",
                        "attachments": attachments,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["date", "from", "to", "subject", "attachments",
                     "snippet", "message_id", "source"])
    writer.writerows(rows)
    body = buf.getvalue().encode("utf-8")
    _atomic_write(out, body)

    manifest: Dict[str, Any] = {
        "job": "mail-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "messages": messages, "failed": failed, "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
