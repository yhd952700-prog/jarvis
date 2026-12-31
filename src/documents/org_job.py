"""Real job: export a folder of .org (Org-mode) files to CSV.

Wiring, not a new parser: headlines/TODO/dates by orgparse (BSD-2-Clause); hand regex deleted.
Counts only: headlines by level, TODO/DONE, SCHEDULED/DEADLINE lines,
list items, tables, src blocks, links, title/author presence.
Headline text, tags, dates, link targets, code and body text are never
exported. Comment lines/blocks are stripped before counting.
Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
import orgparse
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "headline1_count",
    "headline2_count",
    "headline3plus_count",
    "todo_count",
    "done_count",
    "scheduled_count",
    "deadline_count",
    "list_item_count",
    "table_count",
    "src_block_count",
    "link_count",
    "has_title",
    "has_author",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _strip_comments(lines: List[str]) -> List[str]:
    out: List[str] = []
    in_comment = False
    for ln in lines:
        up = ln.strip().upper()
        if up.startswith("#+BEGIN_COMMENT"):
            in_comment = True
            continue
        if in_comment:
            if up.startswith("#+END_COMMENT"):
                in_comment = False
            continue
        if ln.startswith("# ") or ln.strip() == "#":
            continue
        out.append(ln)
    return out


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    lines = _strip_comments(text.splitlines())
    body = "\n".join(lines)
    root = orgparse.loads(body)
    nodes = list(root[1:])
    h1 = sum(1 for n in nodes if n.level == 1)
    h2 = sum(1 for n in nodes if n.level == 2)
    h3 = sum(1 for n in nodes if n.level >= 3)
    has_title = any(ln.upper().startswith("#+TITLE:") for ln in lines)
    if not (h1 or h2 or h3 or has_title):
        raise ValueError("not org")

    def line_count(pred) -> str:
        return str(sum(1 for ln in lines if pred(ln)))
    return {
        "headline1_count": str(h1),
        "headline2_count": str(h2),
        "headline3plus_count": str(h3),
        "todo_count": str(sum(1 for n in nodes if n.todo == "TODO")),
        "done_count": str(sum(1 for n in nodes if n.todo == "DONE")),
        "scheduled_count": str(sum(1 for n in nodes if n.scheduled and n.scheduled.start)),
        "deadline_count": str(sum(1 for n in nodes if n.deadline and n.deadline.start)),
        "list_item_count": line_count(lambda ln: ln.lstrip().startswith(("- ", "+ ")) or (ln.lstrip()[:1].isdigit() and ". " in ln.lstrip()[:5])),
        "table_count": line_count(lambda ln: ln.strip().startswith("|-") and ln.strip().endswith("-|")),
        "src_block_count": line_count(lambda ln: ln.upper().startswith("#+BEGIN_SRC")),
        "link_count": str(body.count("[[")),
        "has_title": "true" if has_title else "false",
        "has_author": "true" if any(ln.upper().startswith("#+AUTHOR:") for ln in lines) else "false",
    }


def export_org_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".org":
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
        "job": "org-to-csv",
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
