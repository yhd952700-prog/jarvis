"""OS 钥匙串唯一权威（keyring，be-add2 分片 A，2026-12-20）。

生成型 KEK 此前落 ``master.key`` 文件、与密文同目录（secret_store
``_resolve_kek``），拿到数据目录即拿到解密整个密钥库的钥匙。本模块
单出口委托 keyring（MIT，实测 25.7.0；Windows Credential Manager /
macOS Keychain / Linux Secret Service，传递依赖 jaraco.*/jeepney/
SecretStorage/pywin32-ctypes 均宽松许可、已在锁内）保管生成型 KEK：
新装默认进 OS 钥匙串、不落盘；后端不可用（无桌面会话的 Linux、
fail/null 后端、``JARVIS_OS_KEYRING=off``）诚实回落 ``master.key``
文件并在状态里标注，绝不冒充已进钥匙串。旧 ``master.key`` 库照旧
解锁，不静默迁移、不劫持。

边界：本模块是服务端内部面，不暴露任何 HTTP 读写删端点——KEK 只
给 secret_store 内部引用，状态面只报后端名/可用性/降级原因类型，
绝不回显明文、条目名或哈希。Space 隔离仍归 secret_store 归属
sidecar 与 vault Owner 门；KEK 是 Owner 级主密钥，不按 Space 分片。
条目以数据目录路径哈希绑定（同机多数据目录互不串扰；数据目录
搬家后条目对不上时 fail-closed，须连同钥匙串条目一起迁移或走
口令/密钥文件路，状态面会如实报不可用而非编造）。
"""
from __future__ import annotations

import base64
import hashlib
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional
from src.common.base64_codec import b64_decode
from src.common.vault_value import vault_backend_name, vault_priority

logger = logging.getLogger(__name__)

__all__ = [
    "delete_kek",
    "load_kek",
    "os_keyring_status",
    "store_kek",
]

_SERVICE = "jarvis-secret-store"
_OPT_OUT_VALUES = frozenset({"0", "off", "false", "no", "disabled"})


def _opted_out() -> bool:
    return os.environ.get("JARVIS_OS_KEYRING", "").strip().lower() \
        in _OPT_OUT_VALUES


def _backend() -> Any:
    """可用 OS 后端或 None（fail/null/低优先级后端一律判不可用）。

    测试以 monkeypatch 本函数注入假后端；生产走 keyring 自动发现。
    """
    if _opted_out():
        return None
    try:
        import keyring
    except ImportError:
        return None
    try:
        backend = keyring.get_keyring()
    except Exception:  # noqa: BLE001 - 后端发现失败即诚实不可用
        return None
    # keyring 自带 fail.Keyring（priority 0，调用即抛）与
    # null.Keyring（priority -1，静默丢弃）都不是真保管。
    if vault_priority(getattr(backend, "priority", 0)) <= 0:
        return None
    module = type(backend).__module__
    if module.startswith(("keyring.backends.fail", "keyring.backends.null")):
        return None
    return backend


def _backend_name(backend: Any) -> str:
    return vault_backend_name(getattr(backend, "name", ""),
                              type(backend).__name__)


def _username(storage_dir: str) -> str:
    if not isinstance(storage_dir, (str, os.PathLike)) \
            or not str(storage_dir).strip():
        return ""
    digest = hashlib.sha256(
        str(Path(storage_dir).expanduser().resolve()).encode("utf-8")
    ).hexdigest()[:16]
    return f"master-kek-{digest}"


def os_keyring_status() -> Dict[str, Any]:
    """计数/状态-only 状态档：可用性与后端名，绝不摊明文/条目。"""
    if _opted_out():
        return {"engine": "keyring", "available": False, "backend": None,
                "degraded_reason": "opted_out"}
    backend = _backend()
    if backend is None:
        return {"engine": "keyring", "available": False, "backend": None,
                "degraded_reason": "backend_unavailable"}
    return {"engine": "keyring", "available": True,
            "backend": _backend_name(backend), "degraded_reason": None}


def load_kek(storage_dir: str) -> Optional[bytes]:
    """读回 32 字节 KEK；无条目/后端不可用/条目损坏一律 None。"""
    if _opted_out():
        return None
    backend = _backend()
    username = _username(storage_dir)
    if backend is None or not username:
        return None
    try:
        raw = backend.get_password(_SERVICE, username)
    except Exception as exc:  # noqa: BLE001 - 只记异常类型不记值
        logger.warning("os keyring read failed: %s", type(exc).__name__)
        return None
    if not isinstance(raw, str) or not raw:
        return None
    try:
        kek = b64_decode(raw)
    except Exception:  # noqa: BLE001 - 损坏条目不冒充可用
        logger.warning("os keyring entry corrupt (not base64)")
        return None
    return kek if len(kek) == 32 else None


def store_kek(storage_dir: str, kek: bytes) -> bool:
    """写入 KEK 并读回校验；任一步失败返回 False（调用方回落文件）。"""
    if not isinstance(kek, (bytes, bytearray)) or len(kek) != 32 \
            or _opted_out():
        return False
    backend = _backend()
    username = _username(storage_dir)
    if backend is None or not username:
        return False
    kek = bytes(kek)
    try:
        backend.set_password(
            _SERVICE, username,
            base64.b64encode(kek).decode("ascii"),
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("os keyring write failed: %s", type(exc).__name__)
        return False
    return load_kek(storage_dir) == kek


def delete_kek(storage_dir: str) -> bool:
    """删除 KEK 条目（轮换/注销面内部用）；不存在亦返回 False。"""
    if _opted_out():
        return False
    backend = _backend()
    username = _username(storage_dir)
    if backend is None or not username:
        return False
    try:
        backend.delete_password(_SERVICE, username)
    except Exception as exc:  # noqa: BLE001
        logger.warning("os keyring delete failed: %s", type(exc).__name__)
        return False
    return True
