"""Real job: export a folder of hosts files to a CSV address inventory.

Wiring, not a resolver: python-hosts (MIT, declared dependency) is
the single hosts-file parsing authority; hand line splitting deleted.
python-hosts silently drops invalid lines, so a fail-closed line
count check rejects any file it could not fully parse. Comments are stripped and never exported, so notes or
tokens in a comment cannot reach the CSV or manifest. A bad file is
recorded failed (exception class only); never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import os
import tempfile
import json
import re
from pathlib import Path
from typing import Any, Dict, List

from python_hosts import Hosts
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "address", "family", "hostnames", "hostname_count"]
_HOST = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)*$")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _rows(raw: bytes) -> List[Dict[str, str]]:
    text = raw.decode("utf-8-sig")
    expected = sum(1 for ln in text.splitlines()
                   if ln.split("#", 1)[0].strip())
    fd, tmp = tempfile.mkstemp(prefix="jarvis-hosts-", suffix=".hosts")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)
        entries = [e for e in Hosts(path=tmp).entries
                   if e.entry_type in ("ipv4", "ipv6")]
    finally:
        os.unlink(tmp)
    if len(entries) != expected:
        raise ValueError("hosts file has unparseable lines")
    rows: List[Dict[str, str]] = []
    for entry in entries:
        names = list(entry.names or [])
        if not names or not all(_HOST.match(n) for n in names):
            raise ValueError("invalid hostname")
        rows.append({"address": str(entry.address),
                     "family": entry.entry_type,
                     "hostnames": " ".join(names),
                     "hostname_count": str(len(names))})
    if not rows:
        raise ValueError("no hosts entries")
    return rows


def export_hosts_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".hosts" and path.name != "hosts":
            skipped += 1
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("too large")
            raw = _read_bounded_bytes(path, MAX_BYTES)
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
        "job": "hosts-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
