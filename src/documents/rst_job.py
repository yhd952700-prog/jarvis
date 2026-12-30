"""Real job: export a folder of .rst (reStructuredText) files to CSV.

Wiring, not a new parser: structure counting with stdlib only (PSF).
Counts only: title/section/subsection headings, directives, list items,
grid tables, code blocks, inline links, image directives, toc presence.
Heading text, link targets, image paths, directive arguments and body
text are never exported. Comment blocks are stripped before counting.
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
    "title_count",
    "section_count",
    "subsection_count",
    "directive_count",
    "list_item_count",
    "table_count",
    "code_block_count",
    "link_count",
    "image_count",
    "has_toc",
]
_DIRECTIVE = re.compile(r"^\s*\.\.\s+[a-zA-Z][\w-]*::")
_ADORN = re.compile(r"^([=\-~^\"'#_*+])\1{2,}\s*$")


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


def _strip_comments(lines: List[str]) -> List[str]:
    out: List[str] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if (
            re.match(r"^\.\.(\s|$)", ln)
            and not _DIRECTIVE.match(ln)
            and not re.match(r"^\.\.\s+(_|\[|\|)", ln)
        ):
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i][:1] in (" ", "\t")):
                i += 1
            continue
        out.append(ln)
        i += 1
    return out


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    lines = _strip_comments(text.splitlines())
    body = "\n".join(lines)
    title = section = subsection = 0
    for i in range(len(lines) - 1):
        head, under = lines[i].strip(), lines[i + 1].strip()
        m = _ADORN.match(under)
        if not head or not m or _ADORN.match(head):
            continue
        if len(under) < 3:
            continue
        if m.group(1) == "=":
            title += 1
        elif m.group(1) == "-":
            section += 1
        else:
            subsection += 1
    directives = [ln for ln in lines if _DIRECTIVE.match(ln)]
    if not (title or section or subsection or directives):
        raise ValueError("not rst")

    def count(pat: str) -> str:
        return str(len(re.findall(pat, body, re.M)))

    return {
        "title_count": str(title),
        "section_count": str(section),
        "subsection_count": str(subsection),
        "directive_count": str(len(directives)),
        "list_item_count": count(r"^\s*(?:[-*+]|\d+[.)])\s+\S"),
        "table_count": count(r"^\+(?:=+\+)+$"),
        "code_block_count": count(r"^\s*\.\.\s+(?:code-block|code)::"),
        "link_count": count(r"`[^`<>]+<[^`<>]+>`_+"),
        "image_count": count(r"^\s*\.\.\s+(?:image|figure)::"),
        "has_toc": "true"
        if re.search(r"^\s*\.\.\s+(?:contents|toctree)::", body, re.M)
        else "false",
    }


def export_rst_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".rst":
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
        "job": "rst-to-csv",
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
