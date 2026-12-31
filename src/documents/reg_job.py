"""Real job: export a folder of Windows .reg files to a CSV inventory.

Wiring129: hand key/value regex replaced by Pygments' Windows
Registry lexer (BSD-2-Clause, already declared) via the
code_highlight single exit; UTF-16/UTF-8 decode stays stdlib.
Only source/key_path/value_name/value_type/action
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
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "key_path", "value_name", "value_type", "action"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _decode(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def _tokens(text: str):
    from src.common.code_highlight import tokenize_code

    chunks, buf = [], ""
    for line in text.splitlines(keepends=True):
        if len(buf) + len(line) > 190_000 and buf:
            chunks.append(buf)
            buf = ""
        buf += line
    if buf:
        chunks.append(buf)
    out = []
    for chunk in chunks:
        toks = tokenize_code(chunk, "registry")
        if toks is None:
            raise ValueError("not a .reg export")
        out.extend(toks)
    return out


def _rows(raw: bytes) -> List[Dict[str, str]]:
    text = _decode(raw)
    first = text.splitlines()[0].strip() if text.splitlines() else ""
    if not (first.startswith("Windows Registry Editor")
            or first.upper() == "REGEDIT4"):
        raise ValueError("not a .reg export")
    toks = [(k, v) for k, v in _tokens(text)
            if k != "Token.Text.Whitespace"]
    rows: List[Dict[str, str]] = []
    key_path = ""
    i = 0
    while i < len(toks):
        kind, value = toks[i]
        if kind == "Token.Keyword" and value == "[":
            j = i + 1
            delete = j < len(toks) and toks[j] == ("Token.Operator", "-")
            if delete:
                j += 1
            if (j + 1 < len(toks)
                    and toks[j][0] == "Token.Name.Builtin"
                    and toks[j + 1][0] == "Token.Keyword"
                    and toks[j + 1][1].endswith("]")):
                key_path = toks[j][1] + toks[j + 1][1][:-1]
                if delete:
                    rows.append({"key_path": key_path, "value_name": "",
                                 "value_type": "", "action": "delete_key"})
                i = j + 2
                continue
        elif kind == "Token.Name.Attribute" and key_path:
            name = ("(default)" if value == "@" else
                    value[1:-1].replace('\\"', '"')
                    .replace("\\\\", "\\"))
            j = i + 1
            if j < len(toks) and toks[j] == ("Token.Operator", "="):
                j += 1
                if j < len(toks):
                    vkind, vvalue = toks[j]
                    if (vkind, vvalue) == ("Token.Operator", "-"):
                        rows.append({"key_path": key_path,
                                     "value_name": name, "value_type": "",
                                     "action": "delete_value"})
                        i = j + 1
                        continue
                    if vkind == "Token.Literal.String":
                        rows.append({"key_path": key_path,
                                     "value_name": name,
                                     "value_type": "string",
                                     "action": "set"})
                        i = j + 1
                        continue
                    if vkind == "Token.Name.Variable":
                        rows.append({"key_path": key_path,
                                     "value_name": name,
                                     "value_type": vvalue.lower(),
                                     "action": "set"})
                        i = j + 1
                        continue
        i += 1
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
        "job": "reg-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
