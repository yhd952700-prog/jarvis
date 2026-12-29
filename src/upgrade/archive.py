"""Archive safety and atomic installation helpers.

A release archive is untrusted input. Before a single byte reaches the real
application tree we reject:

* absolute paths, ``..`` traversal and Windows drive prefixes;
* symlink entries (they would let a package write outside its declared roots);
* entries outside the configured install roots (``data/`` can never be shipped);
* zip bombs above a configurable uncompressed-size ceiling.

Installation itself is atomic per file (temp file + ``fsync`` + ``os.replace``)
so a crash cannot leave a half-written source file.

Shape judgement is the sole authority in ``src.common.archive_value``
(archive-check 20261227): member names, roots, protected patterns,
caps and the package version are judged there, extraction re-judges
every relpath, refuses symlinked parent directories, and bounds the
copy stream by the declared member size. Errors never echo raw
archive-controlled text.

archive-check-d: a present-but-unreadable marker (symlink/dir/
oversized) silently fell back to pyproject, extraction accepted
directory members and had no entry/total caps of its own.

archive-check-e: encrypted/unsupported-compression members
passed validation and crashed extraction raw (echoing the
member name, partial install), huge external_attr rode, and
directory members carried payload sizes.

archive-check-b: file-ancestor member conflicts passed
validation and failed mid-extract, ``is_under`` ran evil/garbage
root hooks, extraction wrote a member under a relpath its
ZipInfo never declared and overwrote duplicate relpaths, and an
invalid marker version silently fell back to pyproject.
"""

from __future__ import annotations

import errno
import os
import tempfile
import tomllib
import zipfile
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from src.common.archive_value import (
    archive_relpath_or_none,
    judged_archive_cap_or_none,
    judged_archive_patterns_or_none,
    judged_archive_roots_or_none,
    package_marker_or_none,
    package_version_or_none,
)
from src.common.path_glob import protected_path_match
from src.common.path_value import path_text_or_none

from .errors import PackageValidationError

_SYMLINK_MODE = 0o120000
_REGULAR_MODE = 0o100000
_MAX_BYTES_CEILING = 64 * 1024 * 1024 * 1024
_MAX_ENTRIES_CEILING = 1_000_000
_MAX_MARKER_BYTES = 1024 * 1024
_EXTRACT_MAX_ENTRIES = 100_000
_EXTRACT_MAX_BYTES = 2 * 1024 * 1024 * 1024


def _supported_compression() -> frozenset:
    methods = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
    try:
        import bz2  # noqa: F401
        methods.add(zipfile.ZIP_BZIP2)
    except ImportError:
        pass
    try:
        import lzma  # noqa: F401
        methods.add(zipfile.ZIP_LZMA)
    except ImportError:
        pass
    return frozenset(methods)


_SUPPORTED_COMPRESSION = _supported_compression()


def _member_shape_ok(info: zipfile.ZipInfo) -> bool:
    """Encrypted/unsupported members refuse before any write."""
    return type(info.external_attr) is int \
        and 0 <= info.external_attr <= 0xFFFFFFFF \
        and type(info.flag_bits) is int \
        and 0 <= info.flag_bits <= 0xFFFF \
        and not info.flag_bits & 0x1 \
        and type(info.compress_type) is int \
        and info.compress_type in _SUPPORTED_COMPRESSION


def safe_relpath(name: str) -> str:
    """Normalise a ZIP member name to a safe relative POSIX path."""
    rel = archive_relpath_or_none(name)
    if rel is None:
        raise PackageValidationError("发布包包含无效路径")
    return rel


def is_under(relpath: str, roots: Iterable[str]) -> bool:
    judged_rel = archive_relpath_or_none(relpath)
    judged_roots = judged_archive_roots_or_none(roots, allow_empty=True)
    if judged_rel is None or judged_roots is None:
        return False
    folded = judged_rel.casefold()
    for root in judged_roots:
        folded_root = root.casefold()
        if folded == folded_root \
                or folded.startswith(folded_root + "/"):
            return True
    return False


def is_protected(relpath: str, patterns: Iterable[str]) -> bool:
    """受保护路径判定：委托 wcmatch 唯一权威（src.common.path_glob）。

    旧手写字面前缀 + ``*.pem`` 后缀实现已删（全球扩展第十三批分片 A）：
    配置 glob 此前静默无效、大小写敏感可绕过，且与 separation 分离审计
    的 fnmatch 口径不一致。
    """
    return protected_path_match(relpath, patterns)


def validate_release_zip(
    archive: zipfile.ZipFile,
    *,
    install_roots: Sequence[str],
    protected_prefixes: Sequence[str],
    max_uncompressed_bytes: int = 2 * 1024 * 1024 * 1024,
    max_entries: int = 100_000,
) -> List[Tuple[str, zipfile.ZipInfo]]:
    """Validate every member; return ``(relpath, info)`` for regular files."""
    roots = judged_archive_roots_or_none(install_roots)
    patterns = judged_archive_patterns_or_none(protected_prefixes)
    byte_cap = judged_archive_cap_or_none(
        max_uncompressed_bytes, _MAX_BYTES_CEILING)
    entry_cap = judged_archive_cap_or_none(max_entries, _MAX_ENTRIES_CEILING)
    if roots is None or patterns is None or byte_cap is None \
            or entry_cap is None:
        raise PackageValidationError("发布包校验参数无效")
    if type(archive) is not zipfile.ZipFile:
        raise PackageValidationError("发布包校验参数无效")
    infos = archive.infolist()
    if len(infos) > entry_cap:
        raise PackageValidationError(f"发布包文件数量过多（{len(infos)}）")
    total = 0
    result: List[Tuple[str, zipfile.ZipInfo]] = []
    seen: set[str] = set()
    file_paths: set[str] = set()
    ancestor_paths: set[str] = set()
    for info in infos:
        rel = safe_relpath(info.filename)
        # Windows filesystems fold case: A.txt and a.txt are one file.
        folded = rel.casefold()
        if folded in seen:
            raise PackageValidationError("发布包包含重复路径")
        seen.add(folded)
        # A file cannot also be a directory: src/a.txt plus
        # src/a.txt/b.txt passes per-member checks and only
        # fails mid-extract, leaving a partial install.
        parts = folded.split("/")
        ancestors = {"/".join(parts[:i]) for i in range(1, len(parts))}
        if ancestors & file_paths:
            raise PackageValidationError("发布包包含路径冲突")
        ancestor_paths |= ancestors
        if not _member_shape_ok(info):
            raise PackageValidationError("发布包成员大小无效")
        mode = (info.external_attr >> 16) & 0o170000
        if mode == _SYMLINK_MODE:
            raise PackageValidationError("发布包含有符号链接，拒绝应用")
        if info.is_dir():
            if type(info.file_size) is not int or info.file_size != 0:
                raise PackageValidationError("发布包成员大小无效")
            if not is_under(rel, roots):
                raise PackageValidationError("发布包试图写入未允许的路径")
            continue
        if mode not in (0, _REGULAR_MODE):
            raise PackageValidationError("发布包含有非普通文件，拒绝应用")
        if not is_under(rel, roots):
            raise PackageValidationError("发布包试图写入未允许的路径")
        if is_protected(rel, patterns):
            raise PackageValidationError("发布包试图写入受保护路径")
        if type(info.file_size) is not int or info.file_size < 0:
            raise PackageValidationError("发布包成员大小无效")
        if folded in ancestor_paths:
            raise PackageValidationError("发布包包含路径冲突")
        file_paths.add(folded)
        total += info.file_size
        if total > byte_cap:
            raise PackageValidationError(
                f"发布包解压后超过上限（{byte_cap} 字节）"
            )
        result.append((rel, info))
    if not result:
        raise PackageValidationError("发布包中没有可安装的文件")
    return result


def _atomic_stream_copy(
    src, target: Path, max_bytes: Optional[int] = None
) -> None:
    if max_bytes is not None and (type(max_bytes) is not int
                                  or not 0 <= max_bytes <= 2 ** 63 - 1):
        raise PackageValidationError("发布包成员大小无效")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=target.name + ".", suffix=".tmp", dir=str(target.parent)
    )
    tmp = Path(tmp_name)
    try:
        written = 0
        with os.fdopen(fd, "wb") as dst:
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                if type(chunk) is not bytes:
                    raise PackageValidationError("发布包成员损坏")
                written += len(chunk)
                if max_bytes is not None and written > max_bytes:
                    raise PackageValidationError(
                        "发布包成员实际大小超过声明大小")
                dst.write(chunk)
            dst.flush()
            os.fsync(dst.fileno())
        os.replace(tmp, target)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def atomic_copy_file(source: Path, target: Path) -> None:
    with open(source, "rb") as src:
        _atomic_stream_copy(src, target)


def _judged_target(root: Path, rel: str) -> Path:
    """Target under ``root``; symlinked parents refuse fail-closed."""
    judged = archive_relpath_or_none(rel)
    if judged is None or judged != rel:
        raise PackageValidationError("发布包包含无效路径")
    current = root
    for part in judged.split("/")[:-1]:
        current = current / part
        if current.is_symlink():
            raise PackageValidationError(
                "安装目录包含符号链接，拒绝写入")
    return root / judged


def extract_zip_members(
    archive: zipfile.ZipFile,
    members: Sequence[Tuple[str, zipfile.ZipInfo]],
    target_root: Path,
) -> List[str]:
    """Extract validated members into ``target_root`` atomically.

    Every relpath is re-judged here (never trust the caller list),
    symlinked parent directories refuse, and each copy stream is
    bounded by the member's declared size.
    """
    root_text = path_text_or_none(target_root)
    if root_text is None:
        raise PackageValidationError("安装目录无效")
    root = Path(root_text)
    if root.is_symlink():
        raise PackageValidationError("安装目录包含符号链接，拒绝写入")
    if type(archive) is not zipfile.ZipFile \
            or type(members) not in (list, tuple):
        raise PackageValidationError("发布包校验参数无效")
    if len(members) > _EXTRACT_MAX_ENTRIES:
        raise PackageValidationError("发布包文件数量过多")
    # Judge the whole list before writing the first file.
    judged: List[Tuple[str, zipfile.ZipInfo, Path]] = []
    total_declared = 0
    seen: set[str] = set()
    for entry in members:
        if type(entry) not in (list, tuple) or len(entry) != 2:
            raise PackageValidationError("发布包校验参数无效")
        rel, info = entry
        if type(info) is not zipfile.ZipInfo:
            raise PackageValidationError("发布包校验参数无效")
        target = _judged_target(root, rel)
        # The relpath must be the member's own declared name:
        # a caller list must not rename content past validation.
        if archive_relpath_or_none(info.filename) != rel:
            raise PackageValidationError("发布包包含无效路径")
        folded = rel.casefold()
        if folded in seen:
            raise PackageValidationError("发布包包含重复路径")
        seen.add(folded)
        if type(info.file_size) is not int or info.file_size < 0:
            raise PackageValidationError("发布包成员大小无效")
        if info.is_dir() or not _member_shape_ok(info) \
                or ((info.external_attr >> 16) & 0o170000) \
                not in (0, _REGULAR_MODE):
            raise PackageValidationError("发布包含有非普通文件，拒绝应用")
        total_declared += info.file_size
        if total_declared > _EXTRACT_MAX_BYTES:
            raise PackageValidationError("发布包解压后超过上限")
        judged.append((rel, info, target))
    installed: List[str] = []
    for rel, info, target in judged:
        # Re-check parents at write time (earlier members may have
        # created directories; a symlink appearing mid-extract
        # must not redirect later writes).
        target = _judged_target(root, rel)
        try:
            with archive.open(info, "r") as src:
                _atomic_stream_copy(src, target, max_bytes=info.file_size)
        except OSError as exc:
            # Disk-full is not member corruption: the manager
            # classifies ENOSPC into its disk error (ci42).
            if getattr(exc, "errno", None) == errno.ENOSPC:
                raise
            raise PackageValidationError("发布包成员损坏") from None
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError,
                EOFError):
            raise PackageValidationError("发布包成员损坏") from None
        installed.append(rel)
    return installed


def _read_bounded(path: Path) -> Optional[bytes]:
    try:
        if path.is_symlink() or not path.is_file():
            return None
        with open(path, "rb") as handle:
            data = handle.read(_MAX_MARKER_BYTES + 1)
    except OSError:
        return None
    if len(data) > _MAX_MARKER_BYTES:
        return None
    return data


def read_package_version(directory: str | Path) -> str:
    """Read a version from a staged package, without falling back to metadata."""
    root_text = path_text_or_none(directory)
    if root_text is None:
        raise PackageValidationError("发布包目录无效")
    root = Path(root_text)
    marker_path = root / "JARVIS_RELEASE.json"
    marker_data = _read_bounded(marker_path)
    if marker_data is None and os.path.lexists(marker_path):
        # Present but unreadable (symlink/dir/oversized) is a
        # tampered package, never a reason to trust pyproject.
        raise PackageValidationError("发布包版本标记无效")
    if marker_data is not None:
        parsed = package_marker_or_none(marker_data)
        if parsed is None:
            raise PackageValidationError("发布包版本标记无效")
        version = package_version_or_none(parsed.get("version"))
        if version is None:
            # A present marker with an invalid version is a
            # tampered package, not a reason to trust pyproject.
            raise PackageValidationError("发布包版本标记无效")
        return version
    pyproject_data = _read_bounded(root / "pyproject.toml")
    if pyproject_data is not None:
        try:
            data = tomllib.loads(pyproject_data.decode("utf-8"))
        except (UnicodeDecodeError, tomllib.TOMLDecodeError):
            data = {}
        project = data.get("project") if isinstance(data, dict) else None
        value = project.get("version") if isinstance(project, dict) else None
        version = package_version_or_none(value)
        if version is not None:
            return version
    raise PackageValidationError(
        "发布包无法确定版本：缺少 JARVIS_RELEASE.json 或带 version 的 pyproject.toml"
    )
