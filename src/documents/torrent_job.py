"""Real job: export a folder of .torrent files to a CSV inventory.

Wiring: torrent-parser (MIT, declared dependency) is the single
bencode parsing authority; hand bencode reader deleted. Counts name,
infohash (sha1 of raw info dict), total bytes, file count, piece length
and private flag. Tracker/announce URLs are never exported. A bad file
is recorded failed (exception class only); never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List

from torrent_parser import BEncoder, TorrentFileParser
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 10 * 1024 * 1024
FIELDS = ["source", "name", "infohash", "total_bytes", "file_count",
          "piece_length", "private"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


_HASH_FIELDS = ["pieces", "ed2k", "filehash", "pieces root"]


def _sorted(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _sorted(value[k]) for k in sorted(value)}
    if isinstance(value, list):
        return [_sorted(item) for item in value]
    return value


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    top = TorrentFileParser(raw).parse()
    if not isinstance(top, dict) or not isinstance(top.get("info"), dict):
        raise ValueError("not a torrent")
    info = top["info"]
    # infohash is sha1 of the canonical bencode of the info dict;
    # re-encode the parsed info with sorted keys via the same library.
    infohash = hashlib.sha1(
        BEncoder(_sorted(info), hash_fields=_HASH_FIELDS).encode(),
        usedforsecurity=False).hexdigest()
    name = info.get("name", "")
    name = name.decode("utf-8", errors="replace") if isinstance(name, bytes) else str(name)
    files = info.get("files")
    if isinstance(files, list):
        total = sum(int(f.get("length", 0)) for f in files if isinstance(f, dict))
        count = len(files)
    else:
        total = int(info.get("length", 0))
        count = 1
    return {"name": name, "infohash": infohash, "total_bytes": str(total),
            "file_count": str(count),
            "piece_length": str(int(info.get("piece length", 0))),
            "private": str(int(info.get("private", 0)))}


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
        try:
            raw = _read_bounded_bytes(path, MAX_BYTES)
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
