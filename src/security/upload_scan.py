"""Upload safety scan — single authority.

Mature cores: stdlib zipfile/tarfile archive inspection (CPython),
OOXML macro part detection, optional ClamAV clamdscan subprocess when
installed. Fail-closed on archive bombs, path traversal members,
macros, and EICAR test signature. No second scanner elsewhere.
"""
from __future__ import annotations
import io
import shutil
import subprocess
import tarfile
import zipfile
from dataclasses import dataclass, field

EICAR = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
MAX_ENTRIES = 10000
MAX_RATIO = 100
MAX_TOTAL = 2 * 1024**3


@dataclass
class ScanResult:
    ok: bool
    findings: list = field(default_factory=list)
    scanner: str = "builtin-archive"


def _bad_member(name: str) -> bool:
    return name.startswith(("/", "\\")) or ".." in name.replace("\\", "/").split("/")


def scan_bytes(data: bytes, filename: str = "") -> ScanResult:
    findings = []
    if EICAR in data:
        findings.append("eicar_test_signature")
    if zipfile.is_zipfile(io.BytesIO(data)):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                infos = z.infolist()
                if len(infos) > MAX_ENTRIES:
                    findings.append("archive_too_many_entries")
                total = sum(i.file_size for i in infos)
                if total > MAX_TOTAL:
                    findings.append("archive_uncompressed_too_large")
                if data and total / max(len(data), 1) > MAX_RATIO and total > 10 * 1024**2:
                    findings.append("archive_bomb_ratio")
                for i in infos:
                    if _bad_member(i.filename):
                        findings.append("archive_path_traversal")
                        break
                names = {i.filename.lower() for i in infos}
                if any(n.endswith("vbaproject.bin") for n in names):
                    findings.append("office_macro_present")
        except zipfile.BadZipFile:
            findings.append("archive_corrupt")
    elif tarfile.is_tarfile(io.BytesIO(data)):
        try:
            with tarfile.open(fileobj=io.BytesIO(data)) as t:
                members = t.getmembers()
                if len(members) > MAX_ENTRIES:
                    findings.append("archive_too_many_entries")
                if any(_bad_member(m.name) or m.issym() or m.islnk() for m in members):
                    findings.append("archive_path_traversal")
        except tarfile.TarError:
            findings.append("archive_corrupt")
    if data[:8] == bytes.fromhex("D0CF11E0A1B11AE1"):
        findings.append("ole_compound_legacy_office")
    scanner = "builtin-archive"
    exe = shutil.which("clamdscan") or shutil.which("clamscan")
    if exe and not findings:
        try:
            p = subprocess.run([exe, "--no-summary", "-"], input=data,
                               capture_output=True, timeout=60)
            scanner = "clamav+builtin-archive"
            if p.returncode == 1:
                findings.append("clamav_infected")
        except (OSError, subprocess.TimeoutExpired):
            findings.append("clamav_unavailable")
    return ScanResult(ok=not findings, findings=findings, scanner=scanner)
