"""Real job: merge a folder of iCalendar (.ics) files into one calendar.

Wiring, not a new parser: parsing/serialising is icalendar
(BSD-2-Clause, declared in pyproject; NOTICE registered with this
job), zero copy, zero new dependency, no self-built iCalendar
parser. Files merge in name order; events dedupe by UID (first
wins, duplicates counted, never silently dropped); VTIMEZONE
components keep once per TZID; events without UID always keep.
A corrupt .ics is recorded failed, non-.ics skipped; neither
aborts the folder nor produces a fake event. ``manifest.json``
beside the output records per-file source SHA-256, kept events
and duplicates plus the output SHA-256.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
MAX_EVENTS = 10000


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def merge_calendars(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Merge every .ics in ``src_dir`` (name order) into ``out_file``."""
    from icalendar import Calendar

    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    if out.suffix.lower() != ".ics":
        raise ValueError("输出文件必须是 .ics")
    out.parent.mkdir(parents=True, exist_ok=True)

    merged = Calendar()
    merged.add("prodid", "-//Jarvis//calendar merge//CN")
    merged.add("version", "2.0")

    entries: List[Dict[str, Any]] = []
    converted = failed = skipped = 0
    total_events = total_duplicates = 0
    seen_uids: set = set()
    seen_tzids: set = set()
    for path in sorted(p for p in src.iterdir()
                       if p.is_file() and not p.is_symlink())[:MAX_FILES]:
        if path.suffix.lower() != ".ics":
            skipped += 1
            entries.append({"source": path.name, "status": "skipped",
                            "error": "不支持的后缀"})
            continue
        if path.stat().st_size > MAX_BYTES:
            failed += 1
            entries.append({"source": path.name, "status": "failed",
                            "error": "ValueError: too large"})
            continue
        source_bytes = _read_bounded_bytes(path, MAX_BYTES)
        entry: Dict[str, Any] = {
            "source": path.name,
            "source_sha256": _sha256(source_bytes),
            "source_bytes": len(source_bytes),
        }
        try:
            cal = Calendar.from_ical(source_bytes)
            components = list(cal.subcomponents)
            if not any(c.name in ("VEVENT", "VTODO", "VJOURNAL")
                       for c in components):
                raise ValueError("日历里没有事件组件")
        except Exception as exc:  # corrupt .ics: record, never abort
            failed += 1
            entry.update(status="failed",
                         error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        kept = duplicates = 0
        for comp in components:
            if comp.name == "VTIMEZONE":
                tzid = str(comp.get("TZID") or "")
                if tzid in seen_tzids:
                    continue
                seen_tzids.add(tzid)
                merged.add_component(comp)
                continue
            uid = comp.get("UID")
            if uid is not None:
                key = (comp.name, str(uid))
                if key in seen_uids:
                    duplicates += 1
                    continue
                seen_uids.add(key)
            merged.add_component(comp)
            kept += 1
        if total_events + kept > MAX_EVENTS:
            raise ValueError(f"事件太多：> {MAX_EVENTS}")
        converted += 1
        total_events += kept
        total_duplicates += duplicates
        entry.update(status="converted", events=kept,
                     duplicates=duplicates)
        entries.append(entry)

    body = merged.to_ical()
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "calendar-merge",
        "source_dir": str(src), "output": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "events": total_events, "duplicates": total_duplicates,
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "files": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
