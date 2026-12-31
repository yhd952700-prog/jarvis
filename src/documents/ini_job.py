"""Real job: convert a folder of INI/CFG config files to JSON.

Wiring, not a new parser: parsing is Python's standard library
``configparser`` (PSF License, ships with CPython; zero copy, zero
new dependency, no self-built INI parser). Interpolation is off so a
literal ``%`` in a value stays literal, strict mode makes duplicate
sections/keys fail instead of silently overwriting, key case is
preserved, and valueless keys become ``null``. ``[DEFAULT]`` is
emitted once as its own object, not smeared into every section.
One ``.json`` per converted file plus ``manifest.json`` with
source/output SHA-256. A corrupt INI file is recorded failed; it
never aborts the folder and never produces a fake success.
"""
from __future__ import annotations

import configparser
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
SUPPORTED_SUFFIXES = {".ini", ".cfg"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _parse_ini(text: str) -> Dict[str, Any]:
    parser = configparser.ConfigParser(
        interpolation=None, strict=True, allow_no_value=True)
    parser.optionxform = str  # preserve key case as written
    parser.read_file(io.StringIO(text))
    document: Dict[str, Any] = {}
    defaults = dict(parser.defaults())
    if defaults:
        document["DEFAULT"] = defaults
    # SectionProxy merges DEFAULT into every section; _sections holds
    # each section's own keys only, which is what a faithful export
    # needs. Fall back to proxy-minus-defaults if internals move.
    raw_sections = getattr(parser, "_sections", None)
    for section in parser.sections():
        if raw_sections is not None and section in raw_sections:
            document[section] = dict(raw_sections[section])
        else:
            document[section] = {
                k: v for k, v in parser[section].items()
                if k not in defaults}
    return document


def convert_ini_folder(src_dir: Any, out_dir: Any) -> Dict[str, Any]:
    """Convert every INI/CFG file in ``src_dir`` to JSON in ``out_dir``."""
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
            document = _parse_ini(source_bytes.decode("utf-8-sig"))
            body = (json.dumps(document, ensure_ascii=False, indent=2)
                    + "\n").encode("utf-8")
        except Exception as exc:  # corrupt INI: record, never abort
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
        "job": "ini-to-json",
        "source_dir": str(src), "output_dir": str(out),
        "converted": converted, "failed": failed, "skipped": skipped,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
