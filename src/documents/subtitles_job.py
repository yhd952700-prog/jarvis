"""Real job: export a folder of subtitle files to one CSV.

Wiring, not a new parser: subtitle files on disk (.srt/.vtt/.ass/.ssa)
are parsed through the single subtitle authority
(voice/subtitles.parse_subtitle_cues; pysubs2 MIT, already declared
in pyproject and NOTICE; no code copied, no new dependency). Each cue becomes one CSV row (start_ms, end_ms, start,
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
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
MAX_CUES = 100000
FIELDS = ("start_ms", "end_ms", "start", "end", "text", "style", "source")
_FORMATS = {".srt": "srt", ".vtt": "vtt", ".ass": "ass", ".ssa": "ass"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _stamp(ms: int) -> str:
    ms = max(0, int(ms))
    hours, rem = divmod(ms, 3600000)
    minutes, rem = divmod(rem, 60000)
    seconds, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def export_subtitles_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every subtitle file in ``src_dir`` to ``out_file`` (CSV)."""
    from src.common.engines import EngineUnavailableError
    from src.voice.subtitles import parse_subtitle_cues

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
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("too large")
            raw = _read_bounded_bytes(path, MAX_BYTES)
            text = raw.decode("utf-8-sig")
            cues, file_comments = parse_subtitle_cues(text, fmt)
            if not cues:
                raise ValueError("no subtitle cues")
        except EngineUnavailableError:
            raise  # engine missing fails the job, not each file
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
                "start_ms": str(event["start"]),
                "end_ms": str(event["end"]),
                "start": _stamp(event["start"]),
                "end": _stamp(event["end"]),
                "text": event["text"].replace("\n", " ").strip(),
                "style": event["style"],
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
