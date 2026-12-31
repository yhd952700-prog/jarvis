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
from src.common.vault_value import (
    vault_backend_name,
    vault_kek_entry,
    vault_priority,
)
from src.common.policy_value import OFF_WORDS

logger = logging.getLogger(__name__)

__all__ = [
    "delete_kek",
    "load_kek",
    "os_keyring_status",
    "store_kek",
]

_SERVICE = "jarvis-secret-store"
_OPT_OUT_VALUES = frozenset(OFF_WORDS)


def _opted_out() -> bool:
    # flag-check-c: shadow spellings of an explicit opt-out
    # ("false"+ZWSP, fullwidth) read as no opt-out; sole
    # canonical word authority env_parse.truthy_in.
    from src.common.env_parse import truthy_in
    return truthy_in(os.environ.get("JARVIS_OS_KEYRING", ""),
                     _OPT_OUT_VALUES)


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
    # 属性爆炸/方法缺失的后端不是真保管：状态面绝不报假可用，
    # 读面绝不因后端形状崩（调用方诚实回落文件）。
    try:
        if vault_priority(getattr(backend, "priority", 0)) <= 0:
            return None
        module = type(backend).__module__
        if isinstance(module, str) and module.startswith(
                ("keyring.backends.fail", "keyring.backends.null")):
            return None
        for method in ("get_password", "set_password", "delete_password"):
            if not callable(getattr(backend, method, None)):
                return None
    except Exception:  # noqa: BLE001 - 后端形状垃圾即不可用
        return None
    return backend


def _backend_name(backend: Any) -> str:
    try:
        name = getattr(backend, "name", "")
    except Exception:  # noqa: BLE001 - 名属性爆炸回落类名
        name = ""
    try:
        fallback = type(backend).__name__
    except Exception:  # noqa: BLE001
        fallback = ""
    return vault_backend_name(name, fallback if isinstance(fallback, str)
                              else "")


def _username(storage_dir: str) -> str:
    """数据目录绑定条目名；路径形状垃圾读空（fail-closed 不崩）。

    bytes/int/爆炸 __fspath__、NUL、代理字符都不是可绑定目录；
    绝不 str() repr 成身份（不同垃圾撞同一条目）。
    """
    try:
        if isinstance(storage_dir, str):
            text = storage_dir
        elif isinstance(storage_dir, os.PathLike):
            text = os.fspath(storage_dir)
        else:
            return ""
        if not isinstance(text, str) or not text.strip() \
                or "\x00" in text:
            return ""
        digest = hashlib.sha256(
            str(Path(text).expanduser().resolve()).encode("utf-8")
        ).hexdigest()[:16]
    except Exception:  # noqa: BLE001 - 路径形状垃圾即无条目
        return ""
    return f"master-kek-{digest}"


def _raw_entry(backend: Any, username: str):
    """(状态, 原值)：absent/present/unknown（读失败绝不读成 absent）。"""
    try:
        raw = backend.get_password(_SERVICE, username)
    except Exception as exc:  # noqa: BLE001 - 只记异常类型不记值
        logger.warning("os keyring read failed: %s", type(exc).__name__)
        return "unknown", None
    if raw is None or raw == "":
        return "absent", None
    return "present", raw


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
    state, raw = _raw_entry(backend, username)
    if state != "present":
        return None
    kek = vault_kek_entry(raw)
    if kek is None:
        logger.warning("os keyring entry corrupt (not canonical kek)")
    return kek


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
    # 绝不覆盖既有条目：load 瞬时失败（钥匙串锁定）时覆盖有效
    # KEK 会让旧 master 永久解不开；同值幂等，异值/损坏先删再写。
    state, raw = _raw_entry(backend, username)
    if state == "unknown":
        return False
    if state == "present":
        return vault_kek_entry(raw) == kek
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
    state, _raw = _raw_entry(backend, username)
    if state != "present":
        return False
    try:
        backend.delete_password(_SERVICE, username)
    except Exception as exc:  # noqa: BLE001
        logger.warning("os keyring delete failed: %s", type(exc).__name__)
        return False
    # 删后验证消失：静默 no-op 后端绝不报假成功（轮换/注销靠它）。
    state, _raw = _raw_entry(backend, username)
    return state == "absent"
