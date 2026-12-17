"""安装版随包哈希清单：生成与逐项校验。

背景：2026-12-06 安装加固只做 10 项必备文件存在性自检（缺失先重拷、仍缺
throw），不验"对不对"——文件损坏 / 错版 / 被旧文件顶替时查不出。本模块把
自检升级为"存在性 + 哈希"：

* 打包时（``packaging/stage_payload.py``）对必备文件逐项算 SHA256，写进随包
  的 ``install-manifest.json``（在安装树根，随 zip / NSIS 两种安装路径到达
  用户机器，不依赖网络、不依赖 git）；
* 装后（``Install-Jarvis.ps1`` 的 ``Test-RequiredFileHashes``，PowerShell 侧
  逐行对齐本模块）与运行期诊断（``src/desktop/diagnostics.py`` 的
  ``_collect_integrity``）逐项比对。

格式复用 ``src/upgrade/filemanifest.py`` 的 FileEntry 口径：条目
``{path, sha256, size}``，严格归一化（64 位十六进制、去重、非空）；问题一律
点名文件，哈希只打前 12 位（与 ``verify_file_manifest`` 同口径）。

清单缺失 / 损坏 / 未覆盖全部必备项都是显性失败（``complete=False`` +
``manifest.status``），绝不静默跳过校验。
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

#: 随包清单文件名（安装树根；PS1 / NSI / diagnostics 三处同名引用）。
INSTALL_MANIFEST_NAME = "install-manifest.json"
#: 清单 schema；改格式时递增，旧版安装器读到未知 schema 即按"损坏"显性失败。
INSTALL_MANIFEST_SCHEMA = "jarvis.install-manifest/1"
INSTALL_MANIFEST_ALGORITHM = "sha256"

#: 人类可读报错里哈希只打前 12 位（与 filemanifest.verify_file_manifest 同口径）。
SHORT_HASH_LEN = 12

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_CHUNK = 1024 * 1024


class InstallManifestError(ValueError):
    """清单本身有问题（缺失 / 解析失败 / schema 不符 / 条目非法 / 覆盖不全）。"""


def short_sha(sha256: str) -> str:
    """12 位哈希前缀（人类可读报错用；诊断 JSON 里另留全值）。"""
    return (sha256 or "")[:SHORT_HASH_LEN]


def sha256_file(path: Path) -> str:
    """流式算文件 SHA256（runtime/python.exe 这类大文件也不整读进内存）。"""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def manifest_digest(files: Sequence[dict[str, Any]]) -> str:
    """对文件级清单做稳定摘要（顺序无关；构造与 filemanifest 同口径）。"""
    digest = hashlib.sha256()
    for entry in sorted(files, key=lambda item: str(item["path"])):
        digest.update(str(entry["path"]).encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(entry["sha256"]).encode("ascii"))
        digest.update(b"\0")
        digest.update(str(entry["size"]).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def _check_relpath(path: str, *, context: str) -> str:
    """清单路径只允许安装树内的相对路径（``/`` 分隔，拒绝盘符 / 绝对 / 上跳）。"""
    if not isinstance(path, str) or not path.strip():
        raise InstallManifestError(f"{context} 中存在缺少 path 的条目")
    normalized = path.strip().replace("\\", "/")
    if (
        normalized.startswith(("/", "../"))
        or "/../" in normalized
        or normalized.endswith("/..")
        or ":" in normalized.split("/")[0]
    ):
        raise InstallManifestError(f"{context} 中的路径不安全：{path!r}")
    return normalized


def _normalize_files(raw_files: Any, *, context: str) -> dict[str, dict[str, Any]]:
    """校验并归一化清单的 files 数组，拒绝空清单、非法条目与重复路径。"""
    if not isinstance(raw_files, list) or not raw_files:
        raise InstallManifestError(f"{context} 的 files 必须是非空数组")
    entries: dict[str, dict[str, Any]] = {}
    for raw in raw_files:
        if not isinstance(raw, dict):
            raise InstallManifestError(f"{context} 中含非对象条目：{raw!r}")
        path = _check_relpath(raw.get("path"), context=context)
        sha256 = str(raw.get("sha256") or "").strip().lower()
        if not _HEX64.match(sha256):
            raise InstallManifestError(f"{context} 中 {path} 的 sha256 不是 64 位十六进制")
        size = raw.get("size")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise InstallManifestError(f"{context} 中 {path} 的 size 无效：{size!r}")
        if path in entries:
            raise InstallManifestError(f"{context} 中存在重复路径：{path}")
        entries[path] = {"path": path, "sha256": sha256, "size": size}
    return entries


def build_install_manifest(
    app_dir: Path, required_paths: Sequence[str], version: str
) -> dict[str, Any]:
    """打包时生成随包清单：必备文件逐项算 SHA256；任一缺失即 raise（不出坏包）。"""
    files: list[dict[str, Any]] = []
    for rel in required_paths:
        target = Path(app_dir) / rel
        if not target.is_file():
            raise InstallManifestError(
                f"打包缺必备文件，无法生成安装哈希清单：{rel}（{target} 不存在）"
            )
        files.append(
            {
                "path": rel,
                "sha256": sha256_file(target),
                "size": target.stat().st_size,
            }
        )
    files.sort(key=lambda item: item["path"])
    return {
        "schema": INSTALL_MANIFEST_SCHEMA,
        "version": version,
        "algorithm": INSTALL_MANIFEST_ALGORITHM,
        "files": files,
    }


def write_install_manifest(
    app_dir: Path, required_paths: Sequence[str], version: str
) -> dict[str, Any]:
    """生成并写出 ``<app_dir>/install-manifest.json``，返回清单内容。"""
    manifest = build_install_manifest(app_dir, required_paths, version)
    target = Path(app_dir) / INSTALL_MANIFEST_NAME
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def load_install_manifest(base: Path) -> dict[str, Any]:
    """严格读入安装树根的随包清单；缺失 / 损坏一律 raise（调用方判显性失败）。"""
    target = Path(base) / INSTALL_MANIFEST_NAME
    if not target.is_file():
        raise InstallManifestError(
            f"安装清单缺失：{INSTALL_MANIFEST_NAME} 不在安装目录（{target}），"
            "无法校验文件哈希——请用同一个安装包重新安装。"
        )
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InstallManifestError(
            f"安装清单损坏：{INSTALL_MANIFEST_NAME} 无法解析"
            f"（{type(exc).__name__}），无法校验文件哈希——"
            "请用同一个安装包重新安装。"
        ) from exc
    if not isinstance(raw, dict):
        raise InstallManifestError(f"安装清单损坏：{INSTALL_MANIFEST_NAME} 顶层不是对象。")
    if raw.get("schema") != INSTALL_MANIFEST_SCHEMA:
        raise InstallManifestError(
            f"安装清单损坏：schema 不是 {INSTALL_MANIFEST_SCHEMA}"
            f"（实为 {raw.get('schema')!r}），无法校验文件哈希。"
        )
    if raw.get("algorithm") != INSTALL_MANIFEST_ALGORITHM:
        raise InstallManifestError(
            f"安装清单损坏：算法不是 {INSTALL_MANIFEST_ALGORITHM}"
            f"（实为 {raw.get('algorithm')!r}），无法校验文件哈希。"
        )
    files = _normalize_files(raw.get("files"), context=INSTALL_MANIFEST_NAME)
    return {
        "schema": raw["schema"],
        "version": raw.get("version"),
        "algorithm": raw["algorithm"],
        "files": files,
    }


def verify_install_hashes(base: Path, required_paths: Sequence[str]) -> dict[str, Any]:
    """逐项校验安装树：存在性 + 哈希（+ 大小）。

    返回 ``{"manifest": {"status": "ok"|"missing"|"corrupt", "error"?},
    "entries": [...], "missing": [...], "mismatched": [...], "errors": [...],
    "complete": bool}``。``entries`` 每项含 ``path / exists / size_ok / sha_ok /
    expected_sha256 / actual_sha256 / status``（status ∈ ok / missing /
    mismatch / unverified / error）；清单缺失或损坏时已存在的文件记
    ``unverified``（比不出，不算过），``complete`` 仍为 False。
    """
    base = Path(base)
    required = list(required_paths)
    manifest_path = base / INSTALL_MANIFEST_NAME
    try:
        manifest = load_install_manifest(base)
        manifest_status: dict[str, Any] = {"status": "ok"}
        expected = manifest["files"]
    except InstallManifestError as exc:
        manifest_status = {
            "status": "missing" if not manifest_path.is_file() else "corrupt",
            "error": str(exc),
        }
        expected = {}
    if manifest_status["status"] == "ok":
        uncovered = [rel for rel in required if rel not in expected]
        if uncovered:
            manifest_status = {
                "status": "corrupt",
                "error": (
                    "安装清单未覆盖全部必备文件，无法校验文件哈希："
                    + "、".join(uncovered)
                    + "。请用同一个安装包重新安装。"
                ),
            }
            expected = {}

    entries: list[dict[str, Any]] = []
    missing: list[str] = []
    mismatched: list[str] = []
    errors: list[str] = []
    for rel in required:
        target = base / rel
        if not target.is_file():
            entries.append(
                {
                    "path": rel,
                    "exists": False,
                    "size_ok": False,
                    "sha_ok": False,
                    "expected_sha256": (expected.get(rel) or {}).get("sha256"),
                    "actual_sha256": None,
                    "status": "missing",
                }
            )
            missing.append(rel)
            continue
        try:
            actual_size = target.stat().st_size
            actual_sha = sha256_file(target)
        except OSError as exc:
            entries.append(
                {
                    "path": rel,
                    "exists": True,
                    "size_ok": False,
                    "sha_ok": False,
                    "expected_sha256": (expected.get(rel) or {}).get("sha256"),
                    "actual_sha256": None,
                    "status": "error",
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            errors.append(rel)
            continue
        wanted = expected.get(rel)
        if wanted is None:
            entries.append(
                {
                    "path": rel,
                    "exists": True,
                    "size_ok": None,
                    "sha_ok": None,
                    "expected_sha256": None,
                    "actual_sha256": actual_sha,
                    "status": "unverified",
                }
            )
            continue
        size_ok = actual_size == wanted["size"]
        sha_ok = actual_sha == wanted["sha256"]
        if size_ok and sha_ok:
            status = "ok"
        else:
            status = "mismatch"
            mismatched.append(rel)
        entries.append(
            {
                "path": rel,
                "exists": True,
                "size_ok": size_ok,
                "sha_ok": sha_ok,
                "expected_sha256": wanted["sha256"],
                "expected_size": wanted["size"],
                "actual_sha256": actual_sha,
                "actual_size": actual_size,
                "status": status,
            }
        )

    complete = manifest_status["status"] == "ok" and not missing and not mismatched and not errors
    return {
        "manifest": manifest_status,
        "entries": entries,
        "missing": missing,
        "mismatched": mismatched,
        "errors": errors,
        "complete": complete,
    }
