"""Real job: export a folder of Windows .reg files to a CSV inventory.

Wiring, not a new registry engine: stdlib ``codecs``/``re`` (PSF
licence) decode the UTF-16/UTF-8 text export. No code copied, no
new dependency. Only source/key_path/value_name/value_type/action
are exported; registry values are never exported, so tokens stored
in a .reg file cannot reach the CSV or manifest. A bad file is
recorded failed (exception class only); it never aborts the folder.
Local files only.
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
FIELDS = ["source", "key_path", "value_name", "value_type", "action"]
_KEY = re.compile(r"^\[(-?)(.+)\]$")
_VALUE = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|@)\s*=\s*(.*)$')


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


def _decode(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def _rows(raw: bytes) -> List[Dict[str, str]]:
    text = _decode(raw)
    lines = [ln.strip() for ln in text.replace("\r\n", "\n").split("\n")]
    if not lines or not (lines[0].startswith("Windows Registry Editor")
                         or lines[0].upper() == "REGEDIT4"):
        raise ValueError("not a .reg export")
    rows: List[Dict[str, str]] = []
    key_path = ""
    for line in lines[1:]:
        if not line or line.startswith(";"):
            continue
        match = _KEY.match(line)
        if match:
            key_path = match.group(2).strip()
            if match.group(1) == "-":
                rows.append({"key_path": key_path, "value_name": "",
                             "value_type": "", "action": "delete_key"})
            continue
        match = _VALUE.match(line)
        if match and key_path:
            name = match.group(1)
            name = "(default)" if name is None else name.replace('\\"', '"').replace("\\\\", "\\")
            value = match.group(2).strip()
            if value == "-":
                rows.append({"key_path": key_path, "value_name": name,
                             "value_type": "", "action": "delete_value"})
                continue
            kind = "string" if value.startswith('"') else value.split(":", 1)[0].lower()
            rows.append({"key_path": key_path, "value_name": name,
                         "value_type": kind, "action": "set"})
    if not rows:
        raise ValueError("no registry entries")
    return rows


def export_reg_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".reg":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            rows = _rows(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed", "error": type(exc).__name__})
            continue
        converted += 1
        records.extend({"source": rel, **row} for row in rows)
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
        "job": "reg-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
