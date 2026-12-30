"""Real job: export a folder of .pod (Perl POD) files to CSV.

Wiring, not a new parser: structure counting with stdlib only (PSF).
Counts only: =head levels, =item, =over, =begin, =for, L<>/B<>/C<>
inline codes, has =pod/=cut.
Heading/paragraph/link/code/comment/body text is never exported.
Bad file recorded failed, never aborts. Local only.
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
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "head1_count",
    "head2_count",
    "head3plus_count",
    "item_count",
    "over_count",
    "begin_count",
    "for_count",
    "link_count",
    "bold_count",
    "code_count",
    "has_pod",
    "has_cut",
]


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
    text = raw.decode("utf-8", errors="strict")

    def count(pat: str) -> str:
        return str(len(re.findall(pat, text, re.M)))

    h1 = count(r"^=head1\s+\S")
    h2 = count(r"^=head2\s+\S")
    h3 = count(r"^=head[3-9]\s+\S")
    has_pod = "1" if re.search(r"^=pod\s*$", text, re.M) else "0"
    if not (int(h1) or int(h2) or int(h3) or int(has_pod)):
        raise ValueError("not pod")
    return {
        "head1_count": h1,
        "head2_count": h2,
        "head3plus_count": h3,
        "item_count": count(r"^=item\s+\S"),
        "over_count": count(r"^=over(?:\s+\d+)?\s*$"),
        "begin_count": count(r"^=begin\s+\S"),
        "for_count": count(r"^=for\s+\S"),
        "link_count": count(r"L<[^>\n]+>"),
        "bold_count": count(r"B<[^>\n]+>"),
        "code_count": count(r"C<[^>\n]+>"),
        "has_pod": has_pod,
        "has_cut": "1" if re.search(r"^=cut\s*$", text, re.M) else "0",
    }


def export_pod_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".pod":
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
        entries.append(
            {
                "source": rel,
                "status": "converted",
                "source_sha256": _sha256(raw),
                "source_bytes": len(raw),
            }
        )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "pod-to-csv",
        "source_dir": str(src),
        "output": str(out),
        "output_sha256": _sha256(body),
        "output_bytes": len(body),
        "converted": converted,
        "entries_count": len(records),
        "failed": failed,
        "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(
        out.parent / "manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    return manifest
