"""Real job: export a folder of .desktop launchers to a CSV inventory.

Wiring, not a new parser: stdlib ``configparser`` (PSF licence)
parses the INI-shaped Desktop Entry. No code copied, no new
dependency. Only source/name/type/categories/terminal and
has_exec/has_url booleans are exported; Exec and URL values are
never exported, so tokens embedded in a launcher cannot reach
the CSV or manifest. A bad file is recorded failed (exception
class only); it never aborts the folder. Local files only.
"""
from __future__ import annotations
import configparser
import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
FIELDS = ["source", "name", "type", "categories", "terminal", "has_exec", "has_url"]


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


def _entry(raw: bytes) -> Dict[str, str]:
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    parser.read_string(raw.decode("utf-8-sig", errors="strict"))
    if not parser.has_section("Desktop Entry"):
        raise ValueError("no Desktop Entry section")
    sec = parser["Desktop Entry"]
    name = (sec.get("Name") or "").strip()
    if not name:
        raise ValueError("no Name")
    cats = ";".join(c.strip() for c in (sec.get("Categories") or "").split(";") if c.strip())
    return {"name": name, "type": (sec.get("Type") or "").strip(),
            "categories": cats,
            "terminal": (sec.get("Terminal") or "").strip().lower(),
            "has_exec": "true" if (sec.get("Exec") or "").strip() else "false",
            "has_url": "true" if (sec.get("URL") or "").strip() else "false"}


def export_desktop_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".desktop":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            row = _entry(raw)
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
        "job": "desktop-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
