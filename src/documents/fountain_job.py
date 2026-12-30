"""Real job: export a folder of .fountain (screenplay) files to CSV.

Wiring, not a new parser: line-type counting with stdlib only (PSF).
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
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List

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
_SCENE = re.compile(r"^(INT\.|EXT\.|EST\.|INT/EXT\.|I/E\.)\s", re.I)
_TITLEKEY = re.compile(
    r"^(Title|Author|Authors|Credit|Source|Draft date|Contact|Copyright|Notes):", re.I
)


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


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    counts = {k: 0 for k in FIELDS[1:]}
    lines = text.splitlines()
    in_dialogue = False
    prev_blank = True
    for i, line in enumerate(lines):
        stripped = line.strip()
        counts["note_count"] += len(re.findall(r"\[\[.*?\]\]", line))
        if not stripped:
            in_dialogue = False
            prev_blank = True
            continue
        if i < 12 and _TITLEKEY.match(stripped) and not counts["scene_count"]:
            counts["titlepage_count"] += 1
        elif _SCENE.match(stripped) or (
            stripped.startswith(".") and len(stripped) > 1 and stripped[1].isalnum()
        ):
            counts["scene_count"] += 1
            in_dialogue = False
        elif re.match(r"^#{1,6}\s", stripped):
            counts["section_count"] += 1
            in_dialogue = False
        elif re.match(r"^=\s", stripped):
            counts["synopsis_count"] += 1
            in_dialogue = False
        elif stripped == "===":
            counts["page_break_count"] += 1
            in_dialogue = False
        elif stripped.startswith(">") and stripped.endswith("<") and len(stripped) > 2:
            counts["centered_count"] += 1
            in_dialogue = False
        elif stripped.startswith(">") or re.match(r"^[A-Z][A-Z ]+TO:$", stripped):
            counts["transition_count"] += 1
            in_dialogue = False
        elif in_dialogue and stripped.startswith("(") and stripped.endswith(")"):
            counts["parenthetical_count"] += 1
        elif (
            prev_blank
            and not in_dialogue
            and len(stripped) <= 60
            and any(c.isalpha() for c in stripped)
            and stripped == stripped.upper()
            and not stripped.endswith((".", "!", "?", ":"))
            and i + 1 < len(lines)
            and lines[i + 1].strip()
        ):
            counts["character_count"] += 1
            in_dialogue = True
        elif in_dialogue:
            counts["dialogue_count"] += 1
        prev_blank = False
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
        raw = path.read_bytes()
        try:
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
