"""Real job: export a folder of X.509 certificates to a CSV inventory.

Wiring, not a new parser: certificates are parsed directly via the
``cryptography`` library (Apache-2.0/BSD, already a declared direct
dependency). No code copied, no new dependency, no self-built X.509
parser. Every certificate becomes one CSV row
(source/subject/issuer/serial/not_before/not_after/sans/is_ca);
``manifest.json`` beside the output records per-file status and
SHA-256. Private keys are never exported: a file holding only a
private key is recorded failed and its contents never reach the CSV.
A bad file is recorded failed; it never aborts the folder and never
produces a fake row. Local files only, no network.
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
MAX_CERTS = 100000
SUFFIXES = {".pem", ".crt", ".cer", ".der"}
FIELDS = ["source", "subject", "issuer", "serial", "not_before",
          "not_after", "sans", "is_ca"]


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


def _certs(raw: bytes) -> List[Dict[str, Any]]:
    from cryptography import x509
    from cryptography.x509.oid import ExtensionOID

    certs = []
    if b"-----BEGIN CERTIFICATE-----" in raw:
        blocks = raw.split(b"-----BEGIN CERTIFICATE-----")[1:]
        for block in blocks:
            pem = (b"-----BEGIN CERTIFICATE-----"
                   + block.split(b"-----END CERTIFICATE-----")[0]
                   + b"-----END CERTIFICATE-----")
            certs.append(x509.load_pem_x509_certificate(pem))
    else:
        certs.append(x509.load_der_x509_certificate(raw))
    rows: List[Dict[str, Any]] = []
    for cert in certs:
        try:
            san_ext = cert.extensions.get_extension_for_oid(
                ExtensionOID.SUBJECT_ALTERNATIVE_NAME).value
            sans = ";".join(san_ext.get_values_for_type(x509.DNSName))
        except x509.ExtensionNotFound:
            sans = ""
        try:
            is_ca = cert.extensions.get_extension_for_oid(
                ExtensionOID.BASIC_CONSTRAINTS).value.ca
        except x509.ExtensionNotFound:
            is_ca = False
        rows.append({
            "subject": cert.subject.rfc4514_string(),
            "issuer": cert.issuer.rfc4514_string(),
            "serial": format(cert.serial_number, "x"),
            "not_before": cert.not_valid_before_utc.isoformat(),
            "not_after": cert.not_valid_after_utc.isoformat(),
            "sans": sans,
            "is_ca": "true" if is_ca else "false",
        })
    return rows


def export_cert_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every X.509 certificate in ``src_dir`` inventory to CSV."""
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
    entries: List[Dict[str, Any]] = []
    records: List[Dict[str, Any]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() not in SUFFIXES:
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            rows = _certs(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        if not rows:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": "no certificate found"})
            continue
        converted += 1
        for row in rows:
            if len(records) >= MAX_CERTS:
                break
            record = {"source": rel}
            record.update(row)
            records.append(record)
        entries.append({"source": rel, "status": "converted",
                        "certificates": len(rows),
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "cert-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "certificates": len(records), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
