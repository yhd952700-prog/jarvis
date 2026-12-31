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
import bz2
import gzip
import io
import lzma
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


_MACRO_EXTS = (".xlsm", ".docm", ".pptm", ".xlsb", ".xltm", ".dotm",
               ".potm", ".ppam", ".xlam", ".sldm")
_NESTED_READ_CAP = 64 * 1024 * 1024
_OLE = bytes.fromhex("D0CF11E0A1B11AE1")


def _macro_member(name) -> bool:
    cleaned = name.strip().rstrip(". ").lower() if type(name) is str else ""
    return cleaned.endswith("vbaproject.bin") or cleaned.endswith(_MACRO_EXTS)


def _inspect(data, depth, acc, budget):
    """递归提取事实（嵌套压缩包/gzip 不得绕过）；有界读，超限读 corrupt。"""
    if EICAR in data:
        acc["eicar"] = True
    if data[:8] == _OLE:
        acc["ole"] = True
    if zipfile.is_zipfile(io.BytesIO(data)):
        acc["kind"] = "zip"
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                infos = z.infolist()
                acc["entries"] += len(infos)
                acc["total"] += sum(i.file_size for i in infos)
                for i in infos:
                    mode = (i.external_attr >> 16) & 0o170000
                    if (_bad_member(i.filename) or mode == 0o120000):
                        acc["bad"] = True
                    if _macro_member(i.filename):
                        acc["macro"] = True
                    if i.flag_bits & 0x1:
                        acc["corrupt"] = True  # 加密成员不可扫，fail-closed
                        continue
                    if i.is_dir() or depth >= 3:
                        if not i.is_dir() and depth >= 3 and i.file_size:
                            acc["corrupt"] = True
                        continue
                    if i.file_size > budget[0]:
                        acc["corrupt"] = True  # 超有界读预算，未全扫
                        continue
                    try:
                        member = z.read(i)
                    except (zipfile.BadZipFile, RuntimeError,
                            NotImplementedError, EOFError, OSError):
                        acc["corrupt"] = True
                        continue
                    budget[0] -= len(member)
                    _inspect(member, depth + 1, acc, budget)
        except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError,
                NotImplementedError, EOFError, OSError):
            acc["corrupt"] = True
        return
    if tarfile.is_tarfile(io.BytesIO(data)):
        if acc["kind"] == "none":
            acc["kind"] = "tar"
        try:
            with tarfile.open(fileobj=io.BytesIO(data)) as t:
                members = t.getmembers()
                acc["entries"] += len(members)
                acc["total"] += sum(max(m.size, 0) for m in members)
                for m in members:
                    if _bad_member(m.name) or m.issym() or m.islnk():
                        acc["bad"] = True
                    if _macro_member(m.name):
                        acc["macro"] = True
                    if not m.isfile() or depth >= 3:
                        if m.isfile() and depth >= 3 and m.size:
                            acc["corrupt"] = True
                        continue
                    if m.size > budget[0]:
                        acc["corrupt"] = True
                        continue
                    try:
                        fh = t.extractfile(m)
                        member = (fh.read(budget[0] + 1)
                                  if fh is not None else b"")
                        if len(member) > budget[0]:
                            acc["corrupt"] = True
                            continue
                    except (tarfile.TarError, EOFError, OSError):
                        acc["corrupt"] = True
                        continue
                    budget[0] -= len(member)
                    _inspect(member, depth + 1, acc, budget)
        except (tarfile.TarError, EOFError, OSError):
            acc["corrupt"] = True
        return

    def _gzip_factory():
        return gzip.GzipFile(fileobj=io.BytesIO(data))

    def _bz2_factory():
        return bz2.BZ2File(io.BytesIO(data))

    def _lzma_factory():
        return lzma.LZMAFile(io.BytesIO(data))

    make_decompressor = None
    if data[:2] == b"\x1f\x8b":
        make_decompressor = _gzip_factory
    elif len(data) > 3 and data[:3] == b"BZh" and data[3:4].isdigit():
        make_decompressor = _bz2_factory
    elif data[:6] == b"\xfd7zXZ\x00":
        make_decompressor = _lzma_factory
    if make_decompressor is not None:
        if acc["kind"] == "none":
            acc["kind"] = "tar"
        try:
            with make_decompressor() as g:
                member = g.read(_NESTED_READ_CAP + 1)
        except (OSError, EOFError, lzma.LZMAError):
            acc["corrupt"] = True
            return
        acc["entries"] += 1
        acc["total"] += len(member)
        if len(member) > _NESTED_READ_CAP or len(member) > budget[0]:
            acc["corrupt"] = True
            member = member[:_NESTED_READ_CAP]
        budget[0] -= min(len(member), budget[0])
        if depth < 3:
            _inspect(member, depth + 1, acc, budget)
        elif member:
            acc["corrupt"] = True
        return
    # Unscannable archive magic (7z/rar/zstd/cab/PK-class that is not a
    # readable zip) must fail closed, never read as plain clean bytes.
    if (data[:6] == b"7z\xbc\xaf\x27\x1c"
            or data[:7] == b"Rar!\x1a\x07\x00"
            or data[:8] == b"Rar!\x1a\x07\x01\x00"
            or data[:4] == b"\x28\xb5\x2f\xfd"
            or data[:4] == b"MSCF"
            or data[:2] == b"PK"):
        if acc["kind"] == "none":
            acc["kind"] = "zip"
        acc["corrupt"] = True


def scan_bytes(data, filename: str = "") -> ScanResult:
    data = upload_bytes(data)  # 非字节 fail-closed，绝不放行未扫
    acc = {"kind": "none", "corrupt": False, "entries": 0, "total": 0,
           "bad": False, "macro": False, "eicar": False, "ole": False}
    if type(filename) is str and filename.strip().rstrip(". ").lower().endswith(_MACRO_EXTS):
        acc["macro"] = True
        if acc["kind"] == "none":
            acc["kind"] = "zip"  # 宏启用 Office 本体即 zip 容器
    _inspect(data, 0, acc, [_NESTED_READ_CAP])
    verdict = _judge({
        "phase": "preliminary",
        "eicar": acc["eicar"],
        "archive_kind": acc["kind"],
        "archive_corrupt": acc["corrupt"],
        "entry_count": acc["entries"],
        "total_uncompressed": acc["total"],
        "data_len": len(data),
        "any_bad_member": acc["bad"],
        "any_macro": acc["macro"],
        "ole_compound": acc["ole"],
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
