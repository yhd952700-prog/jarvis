"""Upload safety scan — single authority.

Mature cores: stdlib zipfile/tarfile archive inspection (CPython),
OOXML macro part detection, optional ClamAV clamdscan subprocess when
installed. Fail-closed on archive bombs, path traversal members,
macros, and EICAR test signature. No second scanner elsewhere.

双引擎 314A：扫描判定（条目/总量/炸弹比阈值、findings 顺序、
ClamAV 时序、ok/scanner 裁定）唯一权威在 TS 核心
sidecar/src/upload-scan-judgement.ts（IPC security.upload_scan，
global_legacy 信封），本模块只提取 typed facts（布尔/计数/大小）
——文件字节、成员名、文件名不进 IPC。zipfile/tarfile/ClamAV
探针留 Python；核心不可用 fail-closed 抛错，绝不放行未扫文件。
"""
from __future__ import annotations
import io
import shutil
import subprocess
import tarfile
import zipfile
from dataclasses import dataclass, field

from src.common.scan_value import bad_member_name, upload_bytes

EICAR = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"


@dataclass
class ScanResult:
    ok: bool
    findings: list = field(default_factory=list)
    scanner: str = "builtin-archive"


def _bad_member(name) -> bool:
    """成员名危险事实提取（判定归 scan_value/TS 核心）。"""
    return bad_member_name(name)


def _judge(params, finding_count=None):
    from src.common.upload_value import scan_verdict_or_none
    from src.dual_engine import upload_scan_judgement as contract

    verdict = scan_verdict_or_none(
        params.get("phase"),
        contract.judge("scan", contract.GLOBAL_SPACE, params),
        finding_count=finding_count)
    if verdict is None:
        raise RuntimeError(
            "upload scan core returned a malformed verdict")
    return verdict


def scan_bytes(data, filename: str = "") -> ScanResult:
    data = upload_bytes(data)  # 非字节 fail-closed，绝不放行未扫
    kind = "none"
    corrupt = False
    entries = 0
    total = 0
    bad = False
    macro = False
    if zipfile.is_zipfile(io.BytesIO(data)):
        kind = "zip"
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                infos = z.infolist()
                entries = len(infos)
                total = sum(i.file_size for i in infos)
                bad = any(_bad_member(i.filename) for i in infos)
                macro = any(
                    i.filename.lower().endswith("vbaproject.bin")
                    for i in infos)
        except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError,
                NotImplementedError, EOFError, OSError):
            corrupt = True
    elif tarfile.is_tarfile(io.BytesIO(data)):
        kind = "tar"
        try:
            with tarfile.open(fileobj=io.BytesIO(data)) as t:
                members = t.getmembers()
                entries = len(members)
                total = sum(max(m.size, 0) for m in members)
                bad = any(_bad_member(m.name) or m.issym() or m.islnk()
                          for m in members)
        except (tarfile.TarError, EOFError, OSError):
            corrupt = True
    verdict = _judge({
        "phase": "preliminary",
        "eicar": EICAR in data,
        "archive_kind": kind,
        "archive_corrupt": corrupt,
        "entry_count": entries,
        "total_uncompressed": total,
        "data_len": len(data),
        "any_bad_member": bad,
        "any_macro": macro,
        "ole_compound": data[:8] == bytes.fromhex("D0CF11E0A1B11AE1"),
    })
    findings = list(verdict["findings"])
    exe = shutil.which("clamdscan") or shutil.which("clamscan")
    ran = False
    error = False
    returncode = None
    if exe and verdict["run_clamav"]:
        try:
            p = subprocess.run([exe, "--no-summary", "-"], input=data,
                               capture_output=True, timeout=60)
            ran = True
            returncode = p.returncode
        except (OSError, subprocess.TimeoutExpired):
            error = True
    final = _judge({
        "phase": "final",
        "finding_count": len(findings),
        "clamav_present": exe is not None,
        "clamav_ran": ran,
        "clamav_error": error,
        "clamav_returncode": returncode,
    }, finding_count=len(findings))
    if final["append"]:
        findings.append(final["append"])
    return ScanResult(ok=final["ok"], findings=findings,
                      scanner=final["scanner"])
