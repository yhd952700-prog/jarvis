"""Real job: export a folder of .pod (Perl POD) files to CSV.

Wiring, not a new parser: structure counting via tree-sitter-pod
1.1.0 (Artistic-2.0 LICENSE original; PyPI metadata says MIT)
grammar AST, tree-sitter runtime already in lock.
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
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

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


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    raw.decode("utf-8", errors="strict")
    import tree_sitter_pod
    from tree_sitter import Language, Parser

    tree = Parser(Language(tree_sitter_pod.language())).parse(raw)
    counts = {"head1": 0, "head2": 0, "head3plus": 0, "item": 0,
              "over": 0, "begin": 0, "for": 0, "L": 0, "B": 0, "C": 0}
    has_pod = has_cut = False

    def node_text(node: Any) -> str:
        return raw[node.start_byte:node.end_byte].decode("utf-8", "replace")

    def walk(node: Any) -> None:
        nonlocal has_pod, has_cut
        if node.type == "command_paragraph":
            cmd = ""
            content = ""
            for child in node.children:
                if child.type == "command":
                    cmd = node_text(child)
                elif child.type == "content":
                    content = node_text(child).strip()
            if cmd in ("=head1", "=head2") and content:
                counts[cmd[1:]] += 1
            elif cmd.startswith("=head") and cmd[5:].isdigit() and content:
                if int(cmd[5:]) >= 3:
                    counts["head3plus"] += 1
            elif cmd == "=item" and content:
                counts["item"] += 1
            elif cmd == "=over" and (not content or content.isdigit()):
                counts["over"] += 1
        elif node.type == "begin_paragraph":
            if any(c.type == "format_name" for c in node.children):
                counts["begin"] += 1
        elif node.type == "for_paragraph":
            if any(c.type == "format_name" for c in node.children):
                counts["for"] += 1
        elif node.type == "pod_paragraph":
            if node_text(node).strip() == "=pod":
                has_pod = True
        elif node.type == "cut_paragraph":
            if node_text(node).strip() == "=cut":
                has_cut = True
        elif node.type == "interior_sequence":
            letter = ""
            has_content = False
            for child in node.children:
                if child.type == "sequence_letter":
                    letter = node_text(child)
                elif child.type in ("content", "interior_sequence"):
                    has_content = True
            if letter in counts and has_content:
                counts[letter] += 1
        for child in node.children:
            walk(child)

    walk(tree.root_node)
    if not (counts["head1"] or counts["head2"] or counts["head3plus"]
            or has_pod):
        raise ValueError("not pod")
    return {
        "head1_count": str(counts["head1"]),
        "head2_count": str(counts["head2"]),
        "head3plus_count": str(counts["head3plus"]),
        "item_count": str(counts["item"]),
        "over_count": str(counts["over"]),
        "begin_count": str(counts["begin"]),
        "for_count": str(counts["for"]),
        "link_count": str(counts["L"]),
        "bold_count": str(counts["B"]),
        "code_count": str(counts["C"]),
        "has_pod": "1" if has_pod else "0",
        "has_cut": "1" if has_cut else "0",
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
