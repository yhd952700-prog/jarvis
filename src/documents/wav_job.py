"""Real job: export a folder of WAV audio files' inventory to one CSV.

Wiring, not a new parser: WAV headers are read directly via the
Python standard library ``wave`` module (PSF License, CPython
bundled). No code copied, no new dependency, no self-built WAV
parser. Every track becomes one CSV row (source/channels/
sample_rate/sample_width_bytes/frames/duration_seconds/
compression); ``manifest.json`` beside the output records per-file
status and SHA-256. A bad WAV is recorded failed; it never aborts
the folder and never produces a fake row. Audio samples are never
exported. Local files only, no network.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
import wave
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_TRACKS = 100000
FIELDS = ["source", "channels", "sample_rate", "sample_width_bytes",
          "frames", "duration_seconds", "compression"]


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


def _track(path: Path) -> Dict[str, Any]:
    with wave.open(str(path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        if rate <= 0:
            raise ValueError("wav has no sample rate")
        return {
            "channels": wf.getnchannels(),
            "sample_rate": rate,
            "sample_width_bytes": wf.getsampwidth(),
            "frames": frames,
            "duration_seconds": f"{frames / rate:.3f}",
            "compression": wf.getcomptype(),
        }


def export_wav_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every WAV track in ``src_dir`` inventory to ``out_file``."""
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
    records: List[Dict[str, Any]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".wav":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            track = _track(path)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        if len(records) >= MAX_TRACKS:
            break
        converted += 1
        record = {"source": rel}
        record.update(track)
        records.append(record)
        entries.append({"source": rel, "status": "converted",
                        "duration_seconds": track["duration_seconds"],
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "wav-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "tracks": len(records), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
