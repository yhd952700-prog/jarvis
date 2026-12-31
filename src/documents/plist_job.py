"""Real job: convert a folder of Apple plist files to JSON.

Wiring, not a new parser: parsing is Python's standard library
``plistlib`` (PSF License, ships with CPython; zero copy, zero new
dependency, no self-built plist parser). Both XML and binary plists
parse through the same call. JSON cannot hold plist dates, data or
UIDs, so they are emitted as tagged objects (``{"$date": iso}``,
``{"$data_base64": ...}``, ``{"$uid": n}``) instead of being
silently flattened or dropped. One ``.json`` per converted file
plus ``manifest.json`` with source/output SHA-256. A corrupt plist
is recorded failed; it never aborts the folder and never produces
a fake success.
"""
from __future__ import annotations

import base64
import datetime
import hashlib
import json
import plistlib
from pathlib import Path
from typing import Any, Dict
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
SUPPORTED_SUFFIXES = {".plist"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, datetime.datetime):
        return {"$date": value.isoformat()}
    if isinstance(value, (bytes, bytearray)):
        return {"$data_base64":
                base64.b64encode(bytes(value)).decode("ascii")}
    if isinstance(value, plistlib.UID):
        return {"$uid": value.data}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise TypeError(f"unsupported plist value: {type(value).__name__}")


def convert_plist_folder(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Convert every plist file in ``src_dir`` to JSON in ``out_dir``."""
    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out == src or src in out.parents:
        raise ValueError("输出文件夹不能在源文件夹里面")
    out.mkdir(parents=True, exist_ok=True)

    entries = []
    converted = failed = skipped = 0
    used: set = set()
    for path in sorted(p for p in src.iterdir()
                       if p.is_file() and not p.is_symlink())[:MAX_FILES]:
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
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
            document = _jsonable(plistlib.loads(source_bytes))
            body = (json.dumps(document, ensure_ascii=False, indent=2)
                    + "\n").encode("utf-8")
        except Exception as exc:  # corrupt plist: record, never abort
            failed += 1
            entry.update(status="failed",
                         error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        out_name = path.stem + ".json"
        n = 2
        while out_name in used:
            out_name = f"{path.stem}_{n}.json"
            n += 1
        used.add(out_name)
        _atomic_write(out / out_name, body)
        converted += 1
        entry.update(status="converted", output=out_name,
                     output_sha256=_sha256(body), output_bytes=len(body))
        entries.append(entry)

    manifest: Dict[str, Any] = {
        "job": "plist-to-json",
        "source_dir": str(src), "output_dir": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
