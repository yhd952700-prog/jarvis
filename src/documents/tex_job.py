"""Real job: export a folder of .tex (LaTeX) files to CSV.

Wiring, not a new parser: structure counting via pylatexenc (MIT, declared dependency),
the single LaTeX parsing authority; hand regex counting deleted.
Counts only: sections, subsections, figure/table/equation environments,
citations, title/author presence. Titles, authors, section headings,
citation keys and body text are never exported. Comments are stripped
before counting. Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List

from pylatexenc.latexwalker import (LatexEnvironmentNode, LatexMacroNode,
                                    LatexWalker)
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "section_count",
    "subsection_count",
    "figure_count",
    "table_count",
    "equation_count",
    "citation_count",
    "has_title",
    "has_author",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    nodes, _pos, _len = LatexWalker(text).get_latex_nodes()
    macros: List[str] = []
    envs: List[str] = []

    def walk(ns: Any) -> None:
        for node in ns or []:
            if node is None:
                continue
            if isinstance(node, LatexMacroNode):
                macros.append(node.macroname)
            elif isinstance(node, LatexEnvironmentNode):
                envs.append(node.environmentname.rstrip("*"))
            walk(getattr(node, "nodelist", None))
            argd = getattr(node, "nodeargd", None)
            if argd is not None:
                walk(argd.argnlist)

    walk(nodes)
    if "documentclass" not in macros and "document" not in envs:
        raise ValueError("not tex")
    return {
        "section_count": str(macros.count("section")),
        "subsection_count": str(macros.count("subsection")),
        "figure_count": str(envs.count("figure")),
        "table_count": str(envs.count("table")),
        "equation_count": str(envs.count("equation")),
        "citation_count": str(sum(1 for m in macros
                                  if m.startswith("cite"))),
        "has_title": "true" if "title" in macros else "false",
        "has_author": "true" if "author" in macros else "false",
    }


def export_tex_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".tex":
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
        "job": "tex-to-csv",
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
