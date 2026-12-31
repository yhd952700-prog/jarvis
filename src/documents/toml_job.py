"""Real job: convert a folder of TOML files to JSON deliverables.

Wiring, not a new parser: parsing goes through the Python standard
library ``tomllib`` (PSF License, CPython built-in; no code copied,
no new dependency), JSON serialising through the standard library
with TOML date/time values rendered ISO-8601. One ``.json`` per
converted file plus ``manifest.json`` with source/output SHA-256.
A corrupt TOML file is recorded failed; it never aborts the folder
and never produces a fake success.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import tomllib
from pathlib import Path
from typing import Any, Dict
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
SUPPORTED_SUFFIXES = {".toml"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_default(value: Any) -> Any:
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    raise TypeError(f"not JSON serialisable: {type(value).__name__}")


def convert_toml_folder(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Convert every TOML file in ``src_dir`` to JSON in ``out_dir``."""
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
            document = tomllib.loads(source_bytes.decode("utf-8"))
            body = (json.dumps(document, ensure_ascii=False, indent=2,
                               default=_json_default) + "\n").encode("utf-8")
        except Exception as exc:  # corrupt TOML: record, never abort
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
        "job": "toml-to-json",
        "source_dir": str(src), "output_dir": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
