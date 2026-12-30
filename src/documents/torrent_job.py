"""Real job: export a folder of .torrent files to a CSV inventory.

Wiring: stdlib only (PSF licence) minimal bencode reader counts name,
infohash (sha1 of raw info dict), total bytes, file count, piece length
and private flag. Tracker/announce URLs are never exported. A bad file
is recorded failed (exception class only); never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

MAX_FILES = 500
MAX_BYTES = 10 * 1024 * 1024
FIELDS = ["source", "name", "infohash", "total_bytes", "file_count",
          "piece_length", "private"]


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


def _decode(data: bytes, i: int) -> Tuple[Any, int]:
    if i >= len(data):
        raise ValueError("truncated")
    c = data[i:i + 1]
    if c == b"i":
        j = data.index(b"e", i)
        return int(data[i + 1:j]), j + 1
    if c == b"l":
        out, i = [], i + 1
        while data[i:i + 1] != b"e":
            v, i = _decode(data, i)
            out.append(v)
        return out, i + 1
    if c == b"d":
        out, i = {}, i + 1
        while data[i:i + 1] != b"e":
            k, i = _decode(data, i)
            v, i = _decode(data, i)
            out[k] = v
        return out, i + 1
    if c.isdigit():
        j = data.index(b":", i)
        n = int(data[i:j])
        start = j + 1
        if start + n > len(data):
            raise ValueError("truncated")
        return data[start:start + n], start + n
    raise ValueError("bad bencode")


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    top, end = _decode(raw, 0)
    if end != len(raw) or not isinstance(top, dict) or b"info" not in top:
        raise ValueError("not a torrent")
    info = top[b"info"]
    if not isinstance(info, dict):
        raise ValueError("not a torrent")
    # infohash over raw info bytes: locate via re-decode span
    i = 1
    infohash = ""
    while i < len(raw) and raw[i:i + 1] != b"e":
        k, i = _decode(raw, i)
        start = i
        _v, i = _decode(raw, i)
        if k == b"info":
            infohash = hashlib.sha1(raw[start:i], usedforsecurity=False).hexdigest()
    name = info.get(b"name", b"")
    name = name.decode("utf-8", errors="replace") if isinstance(name, bytes) else ""
    files = info.get(b"files")
    if isinstance(files, list):
        total = sum(int(f.get(b"length", 0)) for f in files if isinstance(f, dict))
        count = len(files)
    else:
        total = int(info.get(b"length", 0))
        count = 1
    return {"name": name, "infohash": infohash, "total_bytes": str(total),
            "file_count": str(count),
            "piece_length": str(int(info.get(b"piece length", 0))),
            "private": str(int(info.get(b"private", 0)))}


def export_torrent_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".torrent":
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
        "job": "torrent-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
