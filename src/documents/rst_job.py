"""Real job: export a folder of .rst (reStructuredText) files to CSV.

Wiring, not a new parser: docutils publish_doctree is the single
parsing authority (public-domain/BSD-0-Clause, COPYING read).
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
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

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


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    from docutils import nodes
    from docutils.core import publish_doctree

    tree = publish_doctree(
        text,
        settings_overrides={
            "report_level": 5,
            "halt_level": 5,
            "file_insertion_enabled": False,
            "raw_enabled": False,
        },
    )
    title = 1 if tree.get("title") else 0
    section = subsection = 0

    def walk_sections(node: Any, depth: int) -> None:
        nonlocal section, subsection
        for child in node.children:
            if isinstance(child, nodes.section):
                if depth == 0:
                    section += 1
                else:
                    subsection += 1
                walk_sections(child, depth + 1)
            elif hasattr(child, "children"):
                walk_sections(child, depth)

    walk_sections(tree, 0)
    # docutils promotes a lone section to subtitle; it is still a section.
    section += len(list(tree.findall(nodes.subtitle)))
    topics = list(tree.findall(nodes.topic))
    images = [
        n for n in tree.findall(nodes.image)
        if not isinstance(n.parent, nodes.figure)
    ]
    figures = list(tree.findall(nodes.figure))
    code_blocks = [
        n for n in tree.findall(nodes.literal_block)
        if "code" in n.get("classes", [])
    ]
    admonitions = list(tree.findall(nodes.admonition))
    directives = len(topics) + len(images) + len(figures) + len(code_blocks) + len(admonitions)
    if not (title or section or subsection or directives):
        raise ValueError("not rst")
    toc_ids = {id(n) for t in topics for n in t.findall()}

    def outside_toc(node_list: Any) -> int:
        return sum(1 for n in node_list if id(n) not in toc_ids)

    has_toc = any("contents" in t.get("classes", []) for t in topics) or any(
        "toctree" in n.astext() for n in tree.findall(nodes.system_message)
    )
    return {
        "title_count": str(title),
        "section_count": str(section),
        "subsection_count": str(subsection),
        "directive_count": str(directives),
        "list_item_count": str(outside_toc(tree.findall(nodes.list_item))),
        "table_count": str(len(list(tree.findall(nodes.table)))),
        "code_block_count": str(len(code_blocks)),
        "link_count": str(outside_toc(
            n for n in tree.findall(nodes.reference) if n.get("refuri")
        )),
        "image_count": str(len(images) + len(figures)),
        "has_toc": "true" if has_toc else "false",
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
