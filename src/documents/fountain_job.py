"""Real job: export a folder of .fountain (screenplay) files to CSV.

Wiring, not a new parser: element counting via fountain-parser 0.1.1 (MIT), sole authority.
Counts only: INT./EXT. scene headings, character cues, dialogue lines,
parentheticals, transitions, # sections, = synopses, [[notes]],
>centered< lines, === page breaks, title-page key lines. Title/author/
scene/character/dialogue/note/body text is never exported. Bad file
recorded failed, never aborts. Local only.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List

from fountain_parser import parse as _fountain_parse
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "scene_count",
    "character_count",
    "dialogue_count",
    "parenthetical_count",
    "transition_count",
    "section_count",
    "synopsis_count",
    "note_count",
    "centered_count",
    "page_break_count",
    "titlepage_count",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    screenplay = _fountain_parse(text)
    counts = {k: 0 for k in FIELDS[1:]}
    counts["titlepage_count"] = len(screenplay.title_page or {})
    for el in screenplay.elements:
        kind = type(el).__name__
        if kind == "SceneHeading":
            counts["scene_count"] += 1
        elif kind == "Character":
            counts["character_count"] += 1
        elif kind == "Dialogue":
            counts["dialogue_count"] += 1
        elif kind == "Parenthetical":
            counts["parenthetical_count"] += 1
        elif kind == "Transition":
            counts["transition_count"] += 1
        elif kind == "SectionHeading":
            counts["section_count"] += 1
        elif kind == "Synopsis":
            counts["synopsis_count"] += 1
        elif kind == "PageBreak":
            counts["page_break_count"] += 1
        elif kind == "Action":
            if getattr(el, "is_centered", False):
                counts["centered_count"] += 1
            counts["note_count"] += el.text.count("[[")
    if not counts["scene_count"]:
        raise ValueError("not fountain")
    return {k: str(v) for k, v in counts.items()}


def export_fountain_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)
    paths = sorted(p for p in src.rglob("*") if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries: List[Dict[str, Any]] = []
    records: List[Dict[str, str]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".fountain":
            skipped += 1
            continue
        try:
            raw = _read_bounded_bytes(path, MAX_BYTES)
            row = _row(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed", "error": type(exc).__name__})
            continue
        converted += 1
        records.append({"source": rel, **row})
        entries.append(
            {
                "source": rel,
                "status": "converted",
                "source_sha256": _sha256(raw),
                "source_bytes": len(raw),
            }
        )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "fountain-to-csv",
        "source_dir": str(src),
        "output": str(out),
        "output_sha256": _sha256(body),
        "output_bytes": len(body),
        "converted": converted,
        "entries_count": len(records),
        "failed": failed,
        "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(
        out.parent / "manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    return manifest
