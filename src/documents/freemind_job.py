"""Real job: export a folder of .mm (FreeMind/Freeplane) files to CSV.

Wiring, not a new parser: XML parsing delegated to the repo sole
XML authority src.common.xml_parse (lxml, BSD-3-Clause, direct
dependency already in tree; DOCTYPE refused there). Pig-question
audit: freeplane-io 0.10.1 checked on PyPI (licence not stated on
page, read/write abstraction would duplicate the XML authority and
bypass its DOCTYPE refusal), mm2notes is Python-2 era; neither
added. Counts only: nodes, labelled/folded/linked nodes, icons,
arrowlinks, richcontent, attributes, max depth. Node text, notes,
links, attribute names/values are never exported.
Bad file recorded failed, never aborts. Local only.
"""
from __future__ import annotations
import csv, hashlib, io, json, os, tempfile
from src.common.xml_parse import parse_xml
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "node_count", "labelled_node_count",
          "folded_node_count", "linked_node_count", "icon_count",
          "arrowlink_count", "richcontent_count", "attribute_count",
          "max_depth"]

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _atomic_write(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        try: os.unlink(tmp)
        except OSError: pass
        raise

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""

def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    root = parse_xml(raw)
    if _local(root.tag) != "map":
        raise ValueError("not freemind")
    counts = {k: 0 for k in FIELDS[1:]}
    def walk(elem, depth):
        name = _local(elem.tag)
        if name == "node":
            counts["node_count"] += 1
            counts["max_depth"] = max(counts["max_depth"], depth)
            if (elem.get("TEXT") or "").strip():
                counts["labelled_node_count"] += 1
            if elem.get("FOLDED") == "true":
                counts["folded_node_count"] += 1
            if elem.get("LINK"):
                counts["linked_node_count"] += 1
            depth += 1
        elif name == "icon":
            counts["icon_count"] += 1
        elif name == "arrowlink":
            counts["arrowlink_count"] += 1
        elif name == "richcontent":
            counts["richcontent_count"] += 1
        elif name == "attribute":
            counts["attribute_count"] += 1
        for child in elem:
            walk(child, depth)
    walk(root, 1)
    if counts["node_count"] == 0:
        raise ValueError("not freemind")
    return {k: str(v) for k, v in counts.items()}

def export_freemind_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    src = Path(src_dir).resolve(); out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)
    paths = sorted(p for p in src.rglob("*") if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries: List[Dict[str, Any]] = []; records: List[Dict[str, str]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".mm":
            skipped += 1; continue
        raw = path.read_bytes()
        try:
            row = _row(raw)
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
    for record in records: writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "freemind-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
