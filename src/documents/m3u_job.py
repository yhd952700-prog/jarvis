"""Real job: export a folder of .m3u/.m3u8 playlists to a CSV inventory.

Wiring: stdlib only (PSF licence) minimal m3u reader counts entries,
sums EXTINF durations and keeps first title. URLs and file paths are
never exported. A bad file is recorded failed (exception class only);
never aborts. Local only.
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
MAX_BYTES = 10 * 1024 * 1024
FIELDS = ["source", "entry_count", "total_duration_seconds",
          "first_title", "has_extm3u"]
_EXTINF = re.compile(r"^#EXTINF:\s*(-?\d+(?:\.\d+)?)(?:\s[^,]*)?(?:,(.*))?$", re.I)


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
    text = raw.decode("utf-8-sig", errors="strict")
    entries = 0
    total = 0.0
    first = ""
    has_ext = False
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.upper().startswith("#EXTM3U"):
            has_ext = True
            continue
        m = _EXTINF.match(line)
        if m:
            dur = float(m.group(1))
            if dur > 0:
                total += dur
            if not first:
                first = (m.group(2) or "").strip()
            continue
        if line.startswith("#"):
            continue
        entries += 1
    if entries == 0:
        raise ValueError("not a playlist")
    total_s = str(int(total)) if total == int(total) else str(round(total, 3))
    return {"entry_count": str(entries), "total_duration_seconds": total_s,
            "first_title": first, "has_extm3u": "true" if has_ext else "false"}


def export_m3u_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() not in (".m3u", ".m3u8"):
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
        entries.append({"source": rel, "status": "converted",
                        "source_sha256": _sha256(raw), "source_bytes": len(raw)})
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "m3u-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
