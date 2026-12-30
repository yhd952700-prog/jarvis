"""Real job: export a folder of .fdx (Final Draft screenplay) files to CSV.

Wiring, not a new parser: XML structure counting with stdlib
ElementTree only (PSF). DOCTYPE refused (XXE). Counts only: Content
Paragraph Type values (Scene Heading/Action/Character/Dialogue/
Parenthetical/Transition/Shot/other) + TitlePage paragraphs.
Title/author/scene/character/dialogue/body text is never exported.
Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "scene_heading_count",
    "action_count",
    "character_count",
    "dialogue_count",
    "parenthetical_count",
    "transition_count",
    "shot_count",
    "other_count",
    "titlepage_count",
    "paragraph_count",
]
_TYPE_FIELD = {
    "Scene Heading": "scene_heading_count",
    "Action": "action_count",
    "Character": "character_count",
    "Dialogue": "dialogue_count",
    "Parenthetical": "parenthetical_count",
    "Transition": "transition_count",
    "Shot": "shot_count",
}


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


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    if b"<!DOCTYPE" in raw[:4096].upper():
        raise ValueError("doctype refused")
    root = ET.fromstring(raw)
    if _local(root.tag) != "FinalDraft":
        raise ValueError("not fdx")
    counts = {k: 0 for k in FIELDS[1:]}
    for child in root:
        name = _local(child.tag)
        if name == "Content":
            for para in child.iter():
                if _local(para.tag) != "Paragraph":
                    continue
                counts["paragraph_count"] += 1
                field = _TYPE_FIELD.get(para.get("Type") or "", "other_count")
                counts[field] += 1
        elif name == "TitlePage":
            for para in child.iter():
                if _local(para.tag) == "Paragraph":
                    counts["titlepage_count"] += 1
    if not counts["paragraph_count"]:
        raise ValueError("not fdx")
    return {k: str(v) for k, v in counts.items()}


def export_fdx_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".fdx":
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
        "job": "fdx-to-csv",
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
