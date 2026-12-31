"""Real job: batch-generate QR code PNGs from a CSV list.

Wiring, not a new encoder: QR rendering goes directly through the
``qrcode`` library (BSD-3-Clause, declared in pyproject.toml; no
code copied). Input CSV has ``name,content`` columns (header row
optional); each row becomes one PNG in the output folder plus a
``manifest.json`` recording per-row output SHA-256 so delivery can
be verified byte for byte. A bad row (empty content) is recorded
failed; it never aborts the batch and never produces a fake image.
"""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List

from src.common.atomic_write import read_bounded_text
from src.documents.convert_job import _atomic_write, _sha256

MAX_ROWS = 500
MAX_BYTES = 50 * 1024 * 1024
_BAD_NAME_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def _png_name(name: str, taken: set) -> str:
    stem = _BAD_NAME_CHARS.sub("_", name).strip().strip(".") or "qr"
    stem = stem[:80]
    candidate, n = f"{stem}.png", 2
    while candidate in taken:
        candidate = f"{stem}_{n}.png"
        n += 1
    taken.add(candidate)
    return candidate


def _read_rows(src: Path) -> List[Dict[str, str]]:
    if src.stat().st_size > MAX_BYTES:
        raise ValueError("too large")
    text = read_bounded_text(src, MAX_BYTES, encoding="utf-8-sig")
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if rows and [c.strip().lower() for c in rows[0][:2]] == ["name", "content"]:
        rows = rows[1:]
    out = []
    for i, row in enumerate(rows[:MAX_ROWS], start=1):
        if len(row) >= 2:
            out.append({"name": row[0].strip(), "content": row[1].strip()})
        else:
            out.append({"name": f"row{i}", "content": row[0].strip()})
    return out


def batch_qr(src_file: Any, out_dir: Any) -> Dict[str, Any]:
    """Generate one QR PNG per CSV row into ``out_dir``."""
    import qrcode

    src = Path(src_file).resolve()
    out = Path(out_dir).resolve()
    if not src.is_file():
        raise ValueError(f"名单文件不存在：{src}")
    if out == src:
        raise ValueError("输出文件夹不能是名单文件本身")
    rows = _read_rows(src)
    if not rows:
        raise ValueError("名单里没有可生成的行")
    out.mkdir(parents=True, exist_ok=True)

    taken: set = set()
    entries = []
    generated = failed = 0
    for row in rows:
        entry: Dict[str, Any] = {"name": row["name"], "content": row["content"]}
        if not row["content"]:
            failed += 1
            entry.update(status="failed", error="内容为空")
            entries.append(entry)
            continue
        try:
            img = qrcode.make(row["content"])
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            body = buf.getvalue()
        except Exception as exc:  # bad row: record, never abort batch
            failed += 1
            entry.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            entries.append(entry)
            continue
        name = _png_name(row["name"], taken)
        _atomic_write(out / name, body)
        generated += 1
        entry.update(status="generated", output=name,
                     output_sha256=_sha256(body), output_bytes=len(body))
        entries.append(entry)

    if generated == 0:
        raise ValueError("没有成功生成的二维码")
    manifest: Dict[str, Any] = {
        "job": "qr-batch",
        "source": str(src), "output_dir": str(out),
        "generated": generated, "failed": failed,
        "files": entries,
    }
    _atomic_write(out / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
