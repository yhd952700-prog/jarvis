"""Real job: export a folder of subtitle files to one CSV.

Wiring, not a new parser: subtitle files on disk (.srt/.vtt/.ass/.ssa)
are parsed directly with pysubs2 (MIT, already declared in pyproject
and NOTICE as the SRT/VTT subtitle authority; no code copied, no new
dependency). Each cue becomes one CSV row (start_ms, end_ms, start,
end, text, style, source file); comment cues are skipped and counted,
never silently dropped. ``manifest.json`` beside the output records
per-file cues and SHA-256. A file with no cues is recorded failed; it
never aborts the folder and never produces a fake row. Local files
only: nothing is fetched from the network.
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
MAX_CUES = 100000
FIELDS = ("start_ms", "end_ms", "start", "end", "text", "style", "source")
_FORMATS = {".srt": "srt", ".vtt": "vtt", ".ass": "ass", ".ssa": "ass"}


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


def _stamp(ms: int) -> str:
    ms = max(0, int(ms))
    hours, rem = divmod(ms, 3600000)
    minutes, rem = divmod(rem, 60000)
    seconds, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def export_subtitles_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every subtitle file in ``src_dir`` to ``out_file`` (CSV)."""
    import pysubs2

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
    converted = comments = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        fmt = _FORMATS.get(path.suffix.lower())
        if fmt is None:
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
            subs = pysubs2.SSAFile.from_string(text, format_=fmt)
            cues = [e for e in subs.events if not e.is_comment]
            file_comments = len(subs.events) - len(cues)
            if not cues:
                raise ValueError("no subtitle cues")
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        comments += file_comments
        kept = 0
        for event in cues:
            if len(rows) >= MAX_CUES:
                break
            rows.append({
                "start_ms": str(int(event.start)),
                "end_ms": str(int(event.end)),
                "start": _stamp(event.start),
                "end": _stamp(event.end),
                "text": event.plaintext.replace("\n", " ").strip(),
                "style": str(event.style or ""),
                "source": rel,
            })
            kept += 1
        entries.append({"source": rel, "status": "converted",
                        "cues": kept, "comments": file_comments,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS))
    writer.writeheader()
    writer.writerows(rows)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "subtitles-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "cues": len(rows), "comments": comments,
        "failed": failed, "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
