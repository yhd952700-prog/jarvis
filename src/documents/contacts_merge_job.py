"""Real job: merge a folder of vCard (.vcf) contacts into one .vcf.

Wiring, not a new parser: vCard parsing/serialisation goes directly
through vobject (Apache-2.0, declared in pyproject.toml and
NOTICE.md; no code copied). Cards dedupe by UID when present, else
by normalised (name, emails, phones); first copy wins and duplicates
are counted, never silently dropped. ``manifest.json`` beside the
output records per-file contacts and SHA-256. A corrupt .vcf is
recorded failed; it never aborts the folder and never produces a
fake card.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

MAX_FILES = 500
MAX_CONTACTS = 10000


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
        if isinstance(value, list):
            value = " ".join(str(part) for part in value if part)
        text = str(value).strip()
        if text:
            out.append(text)
    return out


def _key(card: Any) -> Tuple[str, ...]:
    uids = _values(card, "uid")
    if uids:
        return ("uid", uids[0])
    names = [n.casefold() for n in _values(card, "fn")]
    emails = sorted(e.casefold() for e in _values(card, "email"))
    phones = sorted(re.sub(r"\D", "", p) for p in _values(card, "tel"))
    return ("identity", names[0] if names else "", ",".join(emails), ",".join(phones))


def merge_contacts(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Merge every vCard in ``src_dir`` (.vcf, recursive) into ``out_file``."""
    import vobject

    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".vcf":
        raise ValueError("输出文件须为 .vcf")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries = []
    kept: List[bytes] = []
    seen = set()
    converted = contacts = duplicates = failed = skipped = 0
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
            serialised = [( _key(c), c.serialize().encode("utf-8")) for c in cards]
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        file_kept = file_dup = 0
        for key, blob in serialised:
            if contacts >= MAX_CONTACTS:
                break
            if key in seen:
                duplicates += 1
                file_dup += 1
                continue
            seen.add(key)
            kept.append(blob if blob.endswith(b"\n") else blob + b"\r\n")
            contacts += 1
            file_kept += 1
        entries.append({"source": rel, "status": "converted",
                        "contacts": file_kept, "duplicates": file_dup,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    body = b"".join(kept)
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "contacts-merge", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "contacts": contacts, "duplicates": duplicates,
        "failed": failed, "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
