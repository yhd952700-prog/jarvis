"""Real job: export a folder of iCalendar (.ics) events to one CSV.

Wiring, not a new parser: iCalendar parsing goes directly through
vobject (Apache-2.0, declared in pyproject.toml and NOTICE.md; no
code copied), CSV writing through the standard library. Each VEVENT
becomes one row (summary, start, end, location, description, uid,
source file); ``manifest.json`` beside the output records per-file
events and SHA-256 so delivery can be verified byte for byte. A
corrupt .ics is recorded failed; it never aborts the folder and
never produces a fake event row.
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


def _text(event: Any, name: str) -> str:
    items = event.contents.get(name, [])
    if not items:
        return ""
    value = getattr(items[0], "value", "")
    return str(value).strip()


def _when(event: Any, name: str) -> str:
    items = event.contents.get(name, [])
    if not items:
        return ""
    value = getattr(items[0], "value", "")
    iso = getattr(value, "isoformat", None)
    return iso() if callable(iso) else str(value).strip()


def export_calendar_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every VEVENT in ``src_dir`` (.ics, recursive) to ``out_file`` CSV."""
    import vobject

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
    converted = events = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".ics":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
            parsed = []
            for cal in vobject.readComponents(text):
                for event in cal.contents.get("vevent", []):
                    parsed.append([
                        _text(event, "summary"), _when(event, "dtstart"),
                        _when(event, "dtend"), _text(event, "location"),
                        _text(event, "description"), _text(event, "uid"), rel,
                    ])
            if not parsed:
                raise ValueError("no VEVENT component")
        except Exception as exc:  # corrupt calendar: record, never abort folder
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        events += len(parsed)
        rows.extend(parsed)
        entries.append({"source": rel, "status": "converted",
                        "events": len(parsed),
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["summary", "start", "end", "location",
                     "description", "uid", "source"])
    writer.writerows(rows)
    body = buf.getvalue().encode("utf-8")
    _atomic_write(out, body)

    manifest: Dict[str, Any] = {
        "job": "calendar-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "events": events, "failed": failed, "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
