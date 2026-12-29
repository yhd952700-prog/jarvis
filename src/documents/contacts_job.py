"""Real job: export a folder of vCard (.vcf) contacts to one CSV.

Wiring, not a new parser: vCard parsing goes directly through
vobject (Apache-2.0, declared in pyproject.toml and NOTICE.md; no
code copied), CSV writing through the standard library. Each card
becomes one row (name, phones, emails, org, title, source file);
``manifest.json`` beside the output records per-file contacts and
SHA-256 so delivery can be verified byte for byte. A corrupt .vcf
is recorded failed; it never aborts the folder and never produces
a fake contact row.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500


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


def _values(card: Any, name: str) -> List[str]:
    out = []
    for item in card.contents.get(name, []):
        value = getattr(item, "value", "")
        if isinstance(value, list):  # ORG may parse as list of parts
            value = " ".join(str(part) for part in value if part)
        text = str(value).strip()
        if text:
            out.append(text)
    return out


def export_contacts_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every vCard in ``src_dir`` (.vcf, recursive) to ``out_file`` CSV."""
    import vobject

    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries = []
    rows: List[List[str]] = []
    converted = contacts = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".vcf":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
            cards = [c for c in vobject.readComponents(text)
                     if getattr(c, "name", "") == "VCARD"]
            if not cards:
                raise ValueError("no VCARD component")
            parsed = []
            for card in cards:
                names = _values(card, "fn")
                parsed.append([
                    names[0] if names else "",
                    "; ".join(_values(card, "tel")),
                    "; ".join(_values(card, "email")),
                    "; ".join(_values(card, "org")),
                    "; ".join(_values(card, "title")),
                    rel,
                ])
        except Exception as exc:  # corrupt card: record, never abort folder
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        contacts += len(parsed)
        rows.extend(parsed)
        entries.append({"source": rel, "status": "converted",
                        "contacts": len(parsed),
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["name", "phones", "emails", "org", "title", "source"])
    writer.writerows(rows)
    body = buf.getvalue().encode("utf-8")
    _atomic_write(out, body)

    manifest: Dict[str, Any] = {
        "job": "contacts-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "contacts": contacts, "failed": failed, "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
