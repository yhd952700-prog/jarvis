"""Fail-closed secret storage subsystem for Jarvis AI OS (SEC-04/05/06).

This module is the *authoritative* secret backend for the OS. It replaces the
previous "silently cache plaintext in memory / sha256-as-encrypt" behaviour with
a real, persisted, encrypted store and a startup gate that **refuses autonomous
execution when no usable backend is configured**.

Design guarantees
-----------------
* ``SecretStore`` is the backend abstraction (get/set/delete/list + health).
* ``LocalEncryptedSecretStore`` encrypts every secret with AES-GCM
  (``cryptography.hazmat``). The data-encryption key (DEK) is wrapped under a
  key-encryption key (KEK) derived from ``JARVIS_SECRET_MASTER_PASSPHRASE``
  (Argon2id, PBKDF2 fallback) or, when no passphrase is given, a generated KEK
  kept in the OS keyring via ``src.common.os_keyring`` (keyring; honest
  ``master.key`` file fallback when no usable OS backend, legacy file
  stores keep unlocking). All on-disk artefacts are ``chmod 0600``
  and survive reload; rotation/re-key is recoverable.
* ``require_secret_backend()`` is the fail-closed gate. A fresh install with
  nothing configured defaults to the local encrypted store with a generated
  KEK (OS keyring first, ``master.key`` 0600 fallback) so the vault is usable
  out of the box for the single owner (2026-12-21 audit P1-1: it used to
  503 forever until an env passphrase was set). It NEVER falls back to an
  in-memory plaintext store in a production context, and an existing
  passphrase-protected store still refuses to unlock without its passphrase
  (no fresh store is invented over it). An explicit dev-only ephemeral
  backend is available behind ``JARVIS_SECRET_DEV_EPHEMERAL`` and is clearly
  marked non-production.
"""

from __future__ import annotations

import abc
import base64
from contextlib import contextmanager
import hashlib
import itertools
import json
import logging
import os
import secrets
import shutil
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.atomic_write import atomic_write_bytes, exclusive_file_lock, fsync_directory
from src.common.data_paths import resolve_store_path
from src.common.path_value import literal_glob_pattern_or_none
from src.common.env_compat import (
    get_env,
    legacy_home_subdir,
    platform_data_dir,
)
from src.common.fs_permissions import ensure_restricted_to_current_user
from src.common.base64_codec import b64_decode, b64_decode_urlsafe
from src.common.atomic_value import strict_json_loads
from src.common.secret_value import (
    reject_ownership_suffix_name, secret_env_flag, secret_kdf,
    secret_name, secret_name_or_raise, secret_passphrase, secret_path,
    secret_space_key, secret_value, secret_value_or_raise,
)

logger = logging.getLogger(__name__)


#: 同进程内所有 LocalEncryptedSecretStore 实例共享的写锁。首次初始化、
#: 轮换与普通写/删都要串行：set 与 rotate 并发时，后写者若用轮换前
#: snapshot/旧 DEK 落盘，值会被覆盖回旧版或 prev 窗口关闭后解不开。
#: RLock + 线程本地深度让 rotate 内部调用 get/set 可重入，文件锁只在
#: 最外层取一次（跨进程串行）。
_MASTER_WRITE_LOCK = threading.RLock()
_MASTER_LOCK_STATE = threading.local()


@contextmanager
def _master_write_lock(master_path: str):
    with _MASTER_WRITE_LOCK:
        depth = getattr(_MASTER_LOCK_STATE, "depth", 0)
        if depth:
            _MASTER_LOCK_STATE.depth = depth + 1
            try:
                yield
            finally:
                _MASTER_LOCK_STATE.depth = depth
            return
        with exclusive_file_lock(
            f"{master_path}.lock", description="密钥库主密钥"
        ):
            _MASTER_LOCK_STATE.depth = 1
            try:
                yield
            finally:
                _MASTER_LOCK_STATE.depth = 0


class SecretBackendUnavailable(RuntimeError):
    """Raised when no usable secret backend is configured.

    This is the fail-closed signal: callers must NOT swallow it and must NOT
    substitute an in-memory plaintext fallback in production.
    """


# --------------------------------------------------------------------------- #
# Environment helpers (posture — single source of truth)
# --------------------------------------------------------------------------- #
# Production-posture detection used to read only ``JARVIS_ENV`` (see
# ``secret_store:49`` in history). Nothing in the deployment ever set that
# variable, so ``is_production()`` was ALWAYS False in production and every
# safety branch silently took the non-production path. The canonical, unified
# resolver now lives in ``src/security/posture.py`` and reads
# ``JARVIS_ENV`` > ``ENVIRONMENT`` > ``APP_ENV``. We re-export from there so
# existing imports of ``is_production`` keep working unchanged.
from .posture import (  # noqa: E402  (re-export; SoT is posture.py)
    PostureUndeterminable,
    deployment_posture,
    describe_posture,
    is_production,
)
__all__ = ["PostureUndeterminable", "deployment_posture", "describe_posture"]


def _env_secret_passphrase() -> Optional[str]:
    # 改名兼容：新名优先，旧名回退（见 common.env_compat）。
    return get_env("JARVIS_SECRET_MASTER_PASSPHRASE") or None


_STORE_DIR_ENV = "JARVIS_SECRET_STORE_DIR"


def _platform_default_store_dir() -> Path:
    """所有覆盖变量都未配置时的默认密钥库目录。

    Windows 为
    ``%LOCALAPPDATA%\\Jarvis\\data\\secrets``，其它平台为
    ``$XDG_DATA_HOME/jarvis/secrets``。不回落到 ``~/.jarvis``。

    改名兼容：见 :mod:`common.env_compat` —— 新目录优先、旧目录回退。
    """
    return (platform_data_dir() / "secrets").resolve()


def _legacy_store_dir() -> Path:
    """历史默认落点（只作为迁移来源与失败回退）：``~/.jarvis/secrets``。"""
    return legacy_home_subdir("secrets")


def resolve_secret_store_dir() -> str:
    """解析本地加密密钥库目录，必要时把旧目录整体迁移过来。

    解析顺序：显式 ``JARVIS_SECRET_STORE_DIR``（完全信任、不迁移）→
    ``JARVIS_DATA_DIR``/平台默认数据根 → 旧 ``~/.jarvis/secrets``。

    迁移规则与 RBAC/主密钥一致：新目录已有 → 用新目录、旧目录保留；新目录缺失、
    旧目录存在 → 锁内双重检查 → 复制到带 pid+随机后缀的同目录 staging →
    逐文件 SHA256 + 文件集合校验 → ``os.replace`` 原子落位；任何失败 → 记
    ``ERROR`` 并继续使用旧目录（绝不以空密钥库启动）。

    注意：本模块 2026-11 时还没有运行时调用方，但一旦接线就会成为持久密钥落点；
    先把位置收进统一数据根，避免"以后接上就悄悄写 C 盘"。
    """
    explicit = (get_env(_STORE_DIR_ENV) or "").strip()
    if explicit:
        return explicit
    target = Path(resolve_store_path("secrets", _platform_default_store_dir()))
    return str(_migrate_store_dir_if_needed(target, _legacy_store_dir()))


def _default_store_dir() -> str:
    """本地加密密钥库目录（保留旧函数名供既有调用方使用）。"""
    return resolve_secret_store_dir()


def _migrate_store_dir_if_needed(target: Path, legacy: Path) -> Path:
    if target == legacy:
        return target
    if target.exists():
        if legacy.exists():
            logger.info(
                "密钥库同时存在于新旧位置，使用新位置 %s（旧目录 %s 保留未删）",
                target,
                legacy,
            )
        return target
    if not legacy.exists():
        # 两边都没有：正常初始化，由首次写入创建目录。
        return target

    try:
        with exclusive_file_lock(
            f"{target}.lock", description="密钥库迁移"
        ):
            # 锁内双重检查：等锁期间另一个进程可能已经迁移完成。
            if target.exists():
                return target
            if not legacy.exists():
                return target
            _cleanup_orphan_store_staging(target)
            _copy_store_dir_and_verify(legacy, target)
    except Exception as exc:  # noqa: BLE001 - 任何失败都要退回旧目录，不能空库启动
        logger.error(
            "密钥库迁移失败（%s → %s）：%s: %s；继续使用旧位置 %s，"
            "不会以空密钥库启动。请检查磁盘空间/权限后重试。",
            legacy,
            target,
            type(exc).__name__,
            exc,
            legacy,
        )
        return legacy
    logger.info("密钥库已迁移到 %s；旧目录 %s 已保留未删。", target, legacy)
    return target


def _cleanup_orphan_store_staging(target: Path) -> None:
    """清理上次迁移被强杀留下的 staging 目录（只能在持有迁移锁时调用）。"""
    pattern = literal_glob_pattern_or_none(target.name, ".migrating.*")
    if pattern is None:
        return
    for orphan in target.parent.glob(pattern):
        try:
            shutil.rmtree(orphan)
            logger.info("已清理上次中断留下的密钥库迁移临时目录：%s", orphan)
        except OSError as exc:
            logger.warning(
                "无法清理密钥库迁移临时目录 %s，下次迁移时会再试：%s", orphan, exc
            )


_MAX_TREE_FILES = 10000
_MAX_TREE_FILE_BYTES = 16 * 1024 * 1024


def _tree_digest(root: Path) -> Dict[str, str]:
    """Directory file digests; symlinks refused, bounded streaming.

    Migration must never follow a link and copy a file from outside
    the store into the new secret store; entry count and file size
    are capped and hashing streams.
    """
    digests: Dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise OSError("secret store tree contains a symlink")
        if not path.is_file():
            continue
        if len(digests) >= _MAX_TREE_FILES:
            raise OSError("secret store tree has too many files")
        digest = hashlib.sha256()
        total = 0
        with open(path, "rb") as handle:
            while True:
                chunk = handle.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > _MAX_TREE_FILE_BYTES:
                    raise OSError("secret store file too large")
                digest.update(chunk)
        digests[path.relative_to(root).as_posix()] = digest.hexdigest()
    return digests


def _copy_store_dir_and_verify(source: Path, target: Path) -> None:
    """复制旧密钥库到同目录 staging，逐文件校验后原子替换目录。

    调用方必须已持有 ``<target>.lock``。staging 名带 pid + 随机后缀，与目标同
    目录（保证 ``os.replace`` 不跨卷）；成功后 fsync 内容再原子落位。
    任何失败都在 ``finally`` 清掉**自己的** staging。
    """
    expected = _tree_digest(source)
    if not expected:
        raise OSError(f"旧密钥库目录为空，拒绝用空库覆盖：{source}")
    staging = target.with_name(
        f"{target.name}.migrating.{os.getpid()}.{secrets.token_hex(4)}"
    )
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir()
        for rel, digest in expected.items():
            src = source / rel
            dst = staging / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_symlink() or src.stat().st_size > _MAX_TREE_FILE_BYTES:
                raise OSError("密钥库迁移源文件形状异常")
            payload = src.read_bytes()
            with open(dst, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            _secure_chmod(str(dst))
            if hashlib.sha256(dst.read_bytes()).hexdigest() != digest:
                raise OSError(f"密钥库迁移副本内容不一致：{rel}")
        # 锁内再校验一次源目录：等锁期间旧版本进程可能增删过文件。
        if _tree_digest(source) != expected:
            raise OSError(f"旧密钥库在迁移期间被修改，放弃本次迁移：{source}")
        os.replace(staging, target)
        fsync_directory(target.parent)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


# --------------------------------------------------------------------------- #
# Cryptography primitives
# --------------------------------------------------------------------------- #
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    try:
        from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
        _HAS_ARGON2 = True
    except ImportError:  # pragma: no cover - depends on cryptography build
        Argon2id = None
        _HAS_ARGON2 = False
    CRYPTO_AVAILABLE = True
except ImportError:  # pragma: no cover
    AESGCM = None
    PBKDF2HMAC = None
    Argon2id = None
    hashes = None
    _HAS_ARGON2 = False
    CRYPTO_AVAILABLE = False


_NONCE_LEN = 12


def _secure_chmod(path: str) -> None:
    """把密钥文件收紧为仅当前用户。

    Windows 上 ``os.chmod`` 只切换只读位、不构成访问控制（DACL 仍继承
    父目录），必须走 ``ensure_restricted_to_current_user`` 的 DACL 收紧
    + 读回复核；POSIX 上该入口退回 0600 并复核 mode 位。收紧失败只记
    告警不抛：密钥已经落盘，抛错反而让调用方以为没写成而重试覆盖。
    """
    try:
        ensure_restricted_to_current_user(Path(path))
    except Exception:  # noqa: BLE001 - 权限收紧失败不掩盖已完成的写入
        logger.warning("收紧密钥文件权限失败：%s", path, exc_info=True)


def _derive_kek(
    passphrase: str,
    salt: bytes,
    kdf: str = "argon2",
    *,
    argon2_time_cost: int = 3,
    argon2_memory_cost: int = 65536,
    argon2_parallelism: int = 4,
    pbkdf2_iterations: int = 600000,
) -> bytes:
    """Derive a 32-byte KEK from a passphrase using Argon2id or PBKDF2."""
    if not CRYPTO_AVAILABLE:
        raise SecretBackendUnavailable(
            "cryptography library required for secret storage"
        )
    # 垃圾形状绝不静默降级 KDF / 无界参数挂死：全判定后才派生。
    judged_pass = secret_passphrase(passphrase)
    judged_kdf = secret_kdf(kdf)
    params_ok = (
        type(salt) is bytes and 8 <= len(salt) <= 64
        and type(argon2_time_cost) is int
        and 1 <= argon2_time_cost <= 10
        and type(argon2_memory_cost) is int
        and 8192 <= argon2_memory_cost <= 1048576
        and type(argon2_parallelism) is int
        and 1 <= argon2_parallelism <= 16
        and type(pbkdf2_iterations) is int
        and 1 <= pbkdf2_iterations <= 5000000)
    if judged_pass is None or judged_kdf is None or not params_ok:
        raise SecretBackendUnavailable("invalid key derivation parameters")
    passphrase, kdf = judged_pass, judged_kdf
    password = passphrase.encode("utf-8") if isinstance(passphrase, str) else passphrase
    if kdf == "argon2" and _HAS_ARGON2:
        try:
            derived = Argon2id(
                salt=salt,
                length=32,
                iterations=argon2_time_cost,
                memory_cost=argon2_memory_cost,
                lanes=argon2_parallelism,
            ).derive(password)
        except TypeError:
            # Older cryptography releases used time_cost/parallelism.
            derived = Argon2id(
                salt=salt,
                length=32,
                time_cost=argon2_time_cost,
                memory_cost=argon2_memory_cost,
                parallelism=argon2_parallelism,
            ).derive(password)
    else:
        derived = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=pbkdf2_iterations,
        ).derive(password)
    return derived


def _name_to_filename(name: str) -> str:
    return base64.urlsafe_b64encode(name.encode("utf-8")).decode("ascii")


def _filename_to_name(fname: str) -> str:
    return b64_decode_urlsafe(fname.encode("ascii")).decode("utf-8")


# --------------------------------------------------------------------------- #
# Space ownership metadata (additive; secret-space)
# --------------------------------------------------------------------------- #
#: set(ownership=PRESERVE_OWNERSHIP) (the default) keeps any existing
#: ownership untouched -- value rotation / OAuth refresh / vault patch
#: must never silently drop or invent a Space binding. Passing a dict
#: binds, passing None explicitly clears back to legacy-global.
PRESERVE_OWNERSHIP = object()
#: get/list(space_id=UNSCOPED) is the legacy owner/root internal path.
#: Passing a concrete space_id (including "" for "no Space context")
#: enforces ownership: space-owned entries are invisible/unusable from
#: any other Space; legacy entries with no ownership stay visible but
#: are always labelled global_legacy / isolated=False.
UNSCOPED = object()

_OWNERSHIP_FIELDS = ("space_id", "company_id", "agent_id")


def normalize_ownership(ownership: Any) -> Optional[Dict[str, str]]:
    """Validate ownership metadata; None/empty -> None (legacy global).

    Only ids are stored -- never any secret value. A binding without a
    space_id is meaningless for isolation, so company/agent alone are
    rejected rather than recorded as a fake binding.
    """
    if ownership is None:
        return None
    if type(ownership) is not dict:
        raise ValueError("ownership must be a dict or None")
    if len(ownership) > len(_OWNERSHIP_FIELDS):
        # Only three fields are ever valid; a giant mapping must not
        # be scanned whole to learn it is garbage (d).
        raise ValueError("unknown ownership fields")
    if any(type(k) is not str for k in ownership):
        raise ValueError("unknown ownership fields")
    out: Dict[str, str] = {}
    for field in _OWNERSHIP_FIELDS:
        raw = ownership.get(field)
        if raw is None or (type(raw) is str and not raw.strip()):
            continue
        # exact text only: an evil strip() must not mint the binding
        token = secret_space_key(raw.strip()) if type(raw) is str else None
        if not token:
            raise ValueError(f"ownership {field} must be a single id token")
        out[field] = token
    unknown = set(ownership) - set(_OWNERSHIP_FIELDS)
    if unknown:
        raise ValueError("unknown ownership fields")
    if not out:
        return None
    if "space_id" not in out:
        raise ValueError("ownership requires space_id")
    return out


def ownership_view(ownership: Optional[Dict[str, str]]) -> Dict[str, Any]:
    """Public, value-free ownership label. Legacy is never dressed up
    as isolated."""
    try:
        if ownership is not None and type(ownership) is not dict:
            raise ValueError("ownership shape")
        meta = normalize_ownership(ownership) if ownership else None
    except Exception:
        return {"scope": "corrupt", "space_id": None,
                "company_id": None, "agent_id": None, "isolated": True}
    if meta is None:
        return {"scope": "global_legacy", "space_id": None,
                "company_id": None, "agent_id": None, "isolated": False}
    return {"scope": "space", "space_id": meta.get("space_id"),
            "company_id": meta.get("company_id"),
            "agent_id": meta.get("agent_id"), "isolated": True}


def ownership_visible_to(ownership: Optional[Dict[str, str]],
                         space_id: Any) -> bool:
    if space_id is UNSCOPED:
        return True
    key = secret_space_key(space_id)
    if key is None:
        return False
    try:
        if ownership is not None and type(ownership) is not dict:
            raise ValueError("ownership shape")
        meta = normalize_ownership(ownership) if ownership else None
    except Exception:
        return False
    if meta is None:
        return True  # legacy global: visible, labelled not isolated
    return meta.get("space_id") == key


# --------------------------------------------------------------------------- #
# Abstraction
# --------------------------------------------------------------------------- #
class SecretStore(abc.ABC):
    """Backend-agnostic secret store.

    Implementations must be safe to call concurrently for independent names
    (the local store serialises per-operation with a lock). ``health()`` reports
    whether the backend is currently usable.
    """

    backend_name: str = "abstract"
    is_production_safe: bool = True

    # -- ownership hooks (backends override for persistence) ------------ #
    def _read_ownership(self, name: str) -> Optional[Dict[str, str]]:
        return getattr(self, "_ownership_fallback", {}).get(name)

    def _write_ownership(self, name: str,
                         ownership: Optional[Dict[str, str]]) -> None:
        fallback = getattr(self, "_ownership_fallback", None)
        if fallback is None:
            fallback = self._ownership_fallback = {}  # type: ignore[attr-defined]
        if ownership is None:
            fallback.pop(name, None)
        else:
            fallback[name] = dict(ownership)

    def get_ownership(self, name: str) -> Dict[str, Any]:
        """Value-free ownership label for ``name`` (legacy if unbound)."""
        name = secret_name(name)
        if name is None:
            return {"scope": "corrupt", "space_id": None,
                    "company_id": None, "agent_id": None,
                    "isolated": True}
        return ownership_view(self._read_ownership(name))

    def set_ownership(self, name: str, ownership: Any) -> Dict[str, Any]:
        """Bind/clear ownership without touching the secret value.

        Idempotent: rebinding the same metadata is a no-op in effect.
        Clearing (None) returns the entry to labelled legacy-global;
        the value itself is never deleted or rewritten here.
        """
        name = secret_name_or_raise(name)
        meta = normalize_ownership(ownership)
        self._write_ownership(name, meta)
        return ownership_view(meta)

    def _check_visible(self, name: str, space_id: Any) -> bool:
        return ownership_visible_to(self._read_ownership(name), space_id)

    def list_metadata(self, space_id: Any = UNSCOPED) -> List[Dict[str, Any]]:
        """Names + ownership labels only; never values."""
        return [{"name": n, "ownership": self.get_ownership(n)}
                for n in self.list(space_id=space_id)]

    @abc.abstractmethod
    def get(self, name: str, space_id: Any = UNSCOPED) -> Optional[str]:
        """Return the decrypted secret, or None if absent/invisible."""

    @abc.abstractmethod
    def set(self, name: str, value: str,
            ownership: Any = PRESERVE_OWNERSHIP) -> None:
        """Store ``value`` under ``name`` (overwrites)."""

    @abc.abstractmethod
    def delete(self, name: str) -> bool:
        """Remove ``name``; return True if it existed."""

    @abc.abstractmethod
    def list(self, space_id: Any = UNSCOPED) -> List[str]:
        """List stored secret names visible to ``space_id``."""

    @abc.abstractmethod
    def health(self) -> bool:
        """Return True if the backend is usable (key material + writable)."""


class InMemorySecretStore(SecretStore):
    """Explicitly dev-only, non-persistent, ephemeral backend.

    NEVER returned by the production path of ``require_secret_backend`` unless
    ``JARVIS_SECRET_DEV_EPHEMERAL`` is set. Secrets live only for the process
    lifetime.
    """

    backend_name = "in-memory(dev-ephemeral)"
    is_production_safe = False

    def __init__(self) -> None:
        self._store: Dict[str, str] = {}
        self._ownership: Dict[str, Dict[str, str]] = {}
        self._lock = threading.RLock()

    def _read_ownership(self, name: str) -> Optional[Dict[str, str]]:
        meta = self._ownership.get(name)
        if not meta:
            return None
        if type(meta) is not dict:
            return {"space_id": "\x00corrupt-ownership"}
        return dict(meta)

    def _write_ownership(self, name: str,
                         ownership: Optional[Dict[str, str]]) -> None:
        if ownership is None:
            self._ownership.pop(name, None)
        else:
            self._ownership[name] = dict(ownership)

    def get(self, name: str, space_id: Any = UNSCOPED) -> Optional[str]:
        name = secret_name(name)
        if name is None:
            return None
        with self._lock:
            if not self._check_visible(name, space_id):
                return None
            return secret_value(self._store.get(name), allow_empty=True)

    def set(self, name: str, value: str,
            ownership: Any = PRESERVE_OWNERSHIP) -> None:
        name = secret_name_or_raise(name)
        value = secret_value_or_raise(value)
        meta = None if ownership is PRESERVE_OWNERSHIP else normalize_ownership(ownership)
        with self._lock:
            existed = name in self._store
            if ownership is not PRESERVE_OWNERSHIP and meta is not None:
                self._write_ownership(name, meta)  # 先收窄，后写值
                self._store[name] = value
            elif ownership is PRESERVE_OWNERSHIP and not existed:
                self._write_ownership(name, None)  # 清孤儿绑定
                self._store[name] = value
            else:
                self._store[name] = value
                if ownership is not PRESERVE_OWNERSHIP:
                    self._write_ownership(name, meta)  # 显式清除最后 widen

    def delete(self, name: str) -> bool:
        name = secret_name(name)
        if name is None:
            return False
        with self._lock:
            existed = name in self._store
            self._store.pop(name, None)
            self._ownership.pop(name, None)
            return existed

    def list(self, space_id: Any = UNSCOPED) -> List[str]:
        with self._lock:
            out: List[str] = []
            for n, v in itertools.islice(self._store.items(), 20000):
                if len(out) >= 10000:
                    break
                judged = secret_name(n)
                if judged is not None and judged == n \
                        and secret_value(v, allow_empty=True) is not None \
                        and self._check_visible(n, space_id):
                    out.append(n)
            return out

    def health(self) -> bool:
        return True


# --------------------------------------------------------------------------- #
# Local encrypted store
# --------------------------------------------------------------------------- #
def _read_generated_kek(path: str) -> bytes:
    """读已落盘的生成型 KEK；非 32 字节一律拒绝（fail-closed）。

    创建侧曾对非 32 字节 key 文件用随机盐派生、解包侧却拿原文当 KEK，
    两边不一致，建出的库重启即解不开。创建与解包现在同口径：只认
    32 字节原始 KEK，其余明确拒绝，绝不静默派生出一次性密钥。
    """
    _secure_chmod(path)  # 老文件读取路径自愈（Windows DACL / POSIX 0600）
    with open(path, "rb") as handle:
        kek = handle.read(33)
    if len(kek) != 32:
        raise SecretBackendUnavailable(
            "master key file must contain exactly 32 bytes; "
            "refusing to derive a one-off KEK"
        )
    return kek


class LocalEncryptedSecretStore(SecretStore):
    """AES-GCM encrypted, file-backed secret store (chmod 0600).

    On-disk layout under ``storage_dir``:
      * ``master.kek`` -- {kek_kind, salt, kdf, params, wrapped_dek}
        (the DEK wrapped under the KEK; chmod 0600)
      * ``<b64url(name)>.bin`` -- {nonce, ct} per secret (chmod 0600)

    The KEK is derived from ``JARVIS_SECRET_MASTER_PASSPHRASE`` when given, else
    from a generated KEK persisted once as ``master.key`` (chmod 0600).
    """

    backend_name = "local-encrypted"
    _MASTER_FILE = "master.kek"
    _GENERATED_KEK_FILE = "master.key"

    def __init__(
        self,
        storage_dir: str,
        passphrase: Optional[str] = None,
        key_file: Optional[str] = None,
        kdf: str = "argon2",
        create: bool = True,
    ) -> None:
        if not CRYPTO_AVAILABLE:
            raise SecretBackendUnavailable(
                "cryptography library required for encrypted secret storage"
            )
        judged_dir = secret_path(storage_dir)
        if judged_dir is None or not isinstance(create, bool):
            raise SecretBackendUnavailable("invalid secret store configuration")
        if passphrase is not None and secret_passphrase(passphrase) is None:
            raise SecretBackendUnavailable("invalid secret store configuration")
        if key_file is not None and secret_path(key_file) is None:
            raise SecretBackendUnavailable("invalid secret store configuration")
        judged_kdf = secret_kdf(kdf)
        if judged_kdf is None:
            raise SecretBackendUnavailable("invalid secret store configuration")
        self._storage_dir = judged_dir
        self._passphrase = (secret_passphrase(passphrase)
                            if passphrase is not None else None)
        self._key_file = secret_path(key_file) if key_file is not None else None
        self._kdf = judged_kdf if (judged_kdf != "argon2" or _HAS_ARGON2) else "pbkdf2"
        self._dek: Optional[bytes] = None
        # 轮换窗口内旧 DEK（以新 KEK 包裹存 master.kek 的
        # prev_wrapped_dek）：轮换中途崩溃/失败时未重加密的密文
        # 仍可读，轮换完成即清除。平时恒 None。
        self._dek_prevs: List[bytes] = []
        #: 已加载 master.kek 内容摘要；master 被其它实例/进程轮换后，
        #: 本实例下一次操作先刷新（同口令换 DEK）或 fail-closed
        #: （口令已换），绝不拿旧 DEK 继续写。
        self._master_digest: Optional[str] = None
        Path(judged_dir).mkdir(parents=True, exist_ok=True)
        self._load_or_create_master(create=create)

    # --- master key material ------------------------------------------------
    def _master_path(self) -> str:
        return os.path.join(self._storage_dir, self._MASTER_FILE)

    def _generated_kek_path(self) -> str:
        return os.path.join(self._storage_dir, self._GENERATED_KEK_FILE)

    def _load_or_create_master(self, create: bool) -> None:
        master_path = self._master_path()
        if os.path.exists(master_path):
            self._dek = self._unwrap_existing(master_path)
            return
        if not create:
            raise SecretBackendUnavailable(
                f"no master key material at {master_path}; refusing to auto-create"
            )
        # 首次初始化必须串行：两个进程同时"看到没有 → 各自生成 DEK/KEK →
        # 覆盖写"时，先落盘的那份会被后者替换，早期用它加密的密文从此解不开。
        with _master_write_lock(master_path):
            # 锁内重查：可能另一个进程/线程刚刚创建完成，必须采纳它，
            # 而不是用本进程刚生成的密钥覆盖。
            if os.path.exists(master_path):
                self._dek = self._unwrap_existing(master_path)
                return
            if self._passphrase is not None and secret_passphrase(
                    self._passphrase, new=True) is None:
                raise SecretBackendUnavailable(
                    "new master passphrase is too short")
            self._dek = secrets.token_bytes(32)
            kek, kek_kind, salt = self._resolve_kek()
            self._wrap_and_persist_master(kek, kek_kind, salt)

    def _resolve_kek(self):
        """Return (KEK, kek_kind, salt).

        生成型 KEK（无口令/无显式密钥文件，model_hub 默认面）优先
        进 OS 钥匙串（单出口 src/common/os_keyring，keyring 真装入）：
        已有钥匙串条目直接复用；新生成先写钥匙串并读回校验，成功
        不落盘（kek_kind="os-keyring"）；后端不可用诚实回落
        master.key 文件（kek_kind="generated"）。已有 master.key
        的旧库照旧读文件，不静默迁移。显式 key_file 永远走文件。
        """
        if self._passphrase:
            salt = secrets.token_bytes(16)
            return _derive_kek(self._passphrase, salt, self._kdf), "passphrase", salt
        if not self._key_file:
            from src.common.os_keyring import load_kek, store_kek

            existing = load_kek(self._storage_dir)
            if existing is not None:
                return existing, "os-keyring", b""
            if not os.path.exists(self._generated_kek_path()):
                kek = secrets.token_bytes(32)
                if store_kek(self._storage_dir, kek):
                    return kek, "os-keyring", b""
                # 钥匙串不可用：诚实回落文件（状态面标注降级）。
                atomic_write_bytes(self._generated_kek_path(), kek)
                _secure_chmod(self._generated_kek_path())
                return kek, "generated", b""
        # Generated KEK stored once (legacy file / explicit key file).
        gen_path = self._key_file or self._generated_kek_path()
        if os.path.exists(gen_path):
            kek = _read_generated_kek(gen_path)
        else:
            kek = secrets.token_bytes(32)
            # 生成型 KEK 只写一次：固定名临时文件 + 截断写会在并发初始化时
            # 互相覆盖，甚至让 master.kek 包裹的 DEK 永远解不开。
            atomic_write_bytes(gen_path, kek)
            _secure_chmod(gen_path)
        return kek, "generated", b""

    def _wrap_and_persist_master(self, kek: bytes, kek_kind: str, salt: bytes,
                                 prev_deks: Optional[List[bytes]] = None) -> None:
        nonce = secrets.token_bytes(_NONCE_LEN)
        wrapped = AESGCM(kek).encrypt(nonce, self._dek, b"dek")
        payload = {
            "version": 1,
            "kek_kind": kek_kind,
            "kdf": self._kdf,
            "salt": base64.b64encode(salt).decode("ascii"),
            "wrapped_dek": base64.b64encode(nonce + wrapped).decode("ascii"),
        }
        if prev_deks:
            # 轮换窗口：旧 DEK 以新 KEK 包裹同存。先落此 master 再逐个
            # 重加密密文——任一步崩溃，未重加密的密文用旧 DEK、新密文
            # 用新 DEK，重启以新口令即可全读，不再半新半旧解不开。
            wrapped_prevs = []
            for prev_dek in prev_deks:
                prev_nonce = secrets.token_bytes(_NONCE_LEN)
                prev_wrapped = AESGCM(kek).encrypt(
                    prev_nonce, prev_dek, b"dek-prev")
                wrapped_prevs.append(base64.b64encode(
                    prev_nonce + prev_wrapped).decode("ascii"))
            payload["prev_wrapped_deks"] = wrapped_prevs
        master_path = self._master_path()
        # 主密钥文件是解密整个密钥库的唯一入口：必须是完整替换，崩溃/并发
        # 都不能留下半截 JSON，也不能被另一个写入者的旧内容覆盖。
        raw = json.dumps(payload).encode("utf-8")
        atomic_write_bytes(master_path, raw)
        _secure_chmod(master_path)
        self._master_digest = hashlib.sha256(raw).hexdigest()

    def _unwrap_existing(self, master_path: str,
                         raw: Optional[bytes] = None) -> bytes:
        _secure_chmod(master_path)  # 老装机文件读取时自愈 DACL/0600
        if raw is None:
            with open(master_path, "rb") as handle:
                raw = handle.read(1_048_577)
        if not isinstance(raw, (bytes, bytearray)) or len(raw) > 1_048_576:
            raise SecretBackendUnavailable("master key material is corrupt")
        try:
            def _no_dup(pairs):
                out = {}
                for k, v in pairs:
                    if k in out:
                        raise ValueError("duplicate key")
                    out[k] = v
                return out
            payload = json.loads(raw.decode("utf-8"),
                                 object_pairs_hook=_no_dup)
            if not isinstance(payload, dict) \
                    or type(payload.get("version")) is not int \
                    or payload.get("version") != 1 \
                    or payload.get("kek_kind") not in (
                        "passphrase", "os-keyring", "generated") \
                    or secret_kdf(payload.get("kdf")) is None:
                raise ValueError("master payload shape")
            salt = b64_decode(payload.get("salt", ""))
            blob = b64_decode(payload["wrapped_dek"])
            if len(salt) > 64 or not (28 <= len(blob) <= 4096):
                raise ValueError("master payload shape")
            prev_raw = payload.get("prev_wrapped_deks")
            if prev_raw is not None and (
                    not isinstance(prev_raw, list) or len(prev_raw) > 8):
                raise ValueError("master payload shape")
        except SecretBackendUnavailable:
            raise
        except Exception:
            raise SecretBackendUnavailable(
                "master key material is corrupt") from None
        nonce, wrapped = blob[:_NONCE_LEN], blob[_NONCE_LEN:]
        if payload.get("kek_kind") == "passphrase":
            if not self._passphrase:
                raise SecretBackendUnavailable(
                    "master key is passphrase-protected; "
                    "JARVIS_SECRET_MASTER_PASSPHRASE is required to unlock it"
                )
            kek = _derive_kek(self._passphrase, salt, payload.get("kdf", self._kdf))
        elif payload.get("kek_kind") == "os-keyring" and not self._key_file:
            from src.common.os_keyring import load_kek

            kek = load_kek(self._storage_dir)
            if kek is None:
                raise SecretBackendUnavailable(
                    "master KEK is in the OS keyring but no usable "
                    "keyring entry was found for this data directory; "
                    "cannot unlock store (fail-closed, no fallback "
                    "key invented)"
                )
        else:
            gen_path = self._key_file or self._generated_kek_path()
            if not os.path.exists(gen_path):
                # 文件丢失但钥匙串有条目（手工迁移）时以钥匙串为准；
                # 两处皆无才 fail-closed。
                kek = None
                if not self._key_file:
                    from src.common.os_keyring import load_kek

                    kek = load_kek(self._storage_dir)
                if kek is None:
                    raise SecretBackendUnavailable(
                        f"generated KEK file missing at {gen_path}; cannot unlock store"
                    )
            else:
                kek = _read_generated_kek(gen_path)
        try:
            dek = AESGCM(kek).decrypt(nonce, wrapped, b"dek")
        except Exception:  # invalid tag => wrong passphrase / corrupt KEK
            raise SecretBackendUnavailable(
                "unable to decrypt master key material") from None
        prev_blobs_b64 = payload.get("prev_wrapped_deks") or (
            [payload["prev_wrapped_dek"]]
            if payload.get("prev_wrapped_dek") else [])
        if not isinstance(prev_blobs_b64, list):
            raise SecretBackendUnavailable(
                "master key material is corrupt: prev_wrapped_deks")
        prevs: List[bytes] = []
        for prev_blob_b64 in prev_blobs_b64:
            # 上次轮换未完成：旧 DEK 同以当前 KEK 包裹，解出作回退，
            # 未重加密的密文仍可读；下次轮换完成即清除。
            try:
                prev_blob = b64_decode(prev_blob_b64)
                if not (28 <= len(prev_blob) <= 4096):
                    raise ValueError("prev blob shape")
                prevs.append(AESGCM(kek).decrypt(
                    prev_blob[:_NONCE_LEN], prev_blob[_NONCE_LEN:],
                    b"dek-prev"))
            except Exception:
                raise SecretBackendUnavailable(
                    "unable to decrypt previous master key material"
                ) from None
        if len(dek) != 32 or any(len(p) != 32 for p in prevs):
            raise SecretBackendUnavailable(
                "master key material is corrupt: DEK length")
        self._dek_prevs = prevs
        self._master_digest = hashlib.sha256(raw).hexdigest()
        return dek

    def _refresh_master_if_changed(self) -> None:
        """master 被轮换后刷新 DEK；旧口令解不开即 fail-closed。

        调用方须持 _master_write_lock。摘要未变是廉价读文件核对。
        """
        if self._master_digest is None:
            return
        master_path = self._master_path()
        try:
            with open(master_path, "rb") as handle:
                raw = handle.read(1_048_577)
        except OSError:
            raise SecretBackendUnavailable(
                "master key material unreadable") from None
        if hashlib.sha256(raw).hexdigest() == self._master_digest:
            return
        self._dek = self._unwrap_existing(master_path, raw=raw)

    # --- secret operations --------------------------------------------------
    def _secret_path(self, name: str) -> str:
        return os.path.join(self._storage_dir, _name_to_filename(name) + ".bin")

    def _ownership_path(self, name: str) -> str:
        # Additive sidecar: ids only, no value. Absence == legacy global.
        # Rollback = delete *.meta.json; value .bin files are untouched.
        return os.path.join(self._storage_dir,
                            _name_to_filename(name) + ".meta.json")

    def _read_ownership(self, name: str) -> Optional[Dict[str, str]]:
        path = self._ownership_path(name)
        if not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as handle:
                raw = handle.read(65537)
            if len(raw) > 65536:
                raise ValueError("ownership file too large")
            ok, payload = strict_json_loads(raw.decode("utf-8"))
            if not ok or type(payload) is not dict:
                raise ValueError("ownership shape")
            return normalize_ownership(payload.get("ownership"))
        except Exception:
            # Corrupt metadata must not silently widen access to a
            # space-owned secret: treat as bound to an unknown space.
            return {"space_id": "\x00corrupt-ownership"}

    def _write_ownership(self, name: str,
                         ownership: Optional[Dict[str, str]]) -> None:
        path = self._ownership_path(name)
        if ownership is None:
            if os.path.exists(path):
                os.remove(path)
            return
        atomic_write_bytes(path, json.dumps(
            {"version": 1, "ownership": ownership}).encode("utf-8"))
        _secure_chmod(path)

    def get_ownership(self, name: str) -> Dict[str, Any]:
        name = secret_name(name)
        if name is None:
            return {"scope": "corrupt", "space_id": None,
                    "company_id": None, "agent_id": None,
                    "isolated": True}
        with _master_write_lock(self._master_path()):
            self._refresh_master_if_changed()
            return ownership_view(self._read_ownership(name))

    def set_ownership(self, name: str, ownership: Any) -> Dict[str, Any]:
        name = secret_name_or_raise(name)
        meta = normalize_ownership(ownership)
        with _master_write_lock(self._master_path()):
            self._refresh_master_if_changed()
            self._write_ownership(name, meta)
            return ownership_view(meta)

    def set(self, name: str, value: str,
            ownership: Any = PRESERVE_OWNERSHIP) -> None:
        name = secret_name_or_raise(name)
        value = secret_value_or_raise(value)
        meta = None if ownership is PRESERVE_OWNERSHIP else normalize_ownership(ownership)
        with _master_write_lock(self._master_path()):
            self._refresh_master_if_changed()
            if self._dek is None:
                raise SecretBackendUnavailable("store not initialised")
            path = self._secret_path(name)
            existed = os.path.exists(path)
            # 写序防崩溃窗 widen：显式绑定先收窄归属再落新值；
            # PRESERVE 新建先清孤儿绑定；显式清除先落值、最后 widen。
            if ownership is not PRESERVE_OWNERSHIP and meta is not None:
                self._write_ownership(name, meta)
            elif ownership is PRESERVE_OWNERSHIP and not existed:
                self._write_ownership(name, None)
            nonce = secrets.token_bytes(_NONCE_LEN)
            ct = AESGCM(self._dek).encrypt(
                nonce, value.encode("utf-8"), name.encode("utf-8")
            )
            atomic_write_bytes(
                path,
                json.dumps(
                    {
                        "nonce": base64.b64encode(nonce).decode("ascii"),
                        "ct": base64.b64encode(ct).decode("ascii"),
                    }
                ).encode("utf-8"),
            )
            _secure_chmod(path)
            if ownership is not PRESERVE_OWNERSHIP and meta is None:
                self._write_ownership(name, None)

    def get(self, name: str, space_id: Any = UNSCOPED) -> Optional[str]:
        name = secret_name(name)
        if name is None:
            return None
        with _master_write_lock(self._master_path()):
            self._refresh_master_if_changed()
            if not self._check_visible(name, space_id):
                return None
            path = self._secret_path(name)
            if not os.path.exists(path):
                return None
            try:
                with open(path, "rb") as handle:
                    raw = handle.read(2_500_001)
                if len(raw) > 2_500_000:
                    raise ValueError("corrupt secret blob")
                ok, blob = strict_json_loads(raw.decode("utf-8"))
                if not ok or type(blob) is not dict or type(
                        blob.get("nonce")) is not str or type(
                        blob.get("ct")) is not str:
                    raise ValueError("corrupt secret blob")
                nonce = b64_decode(blob["nonce"])
                ct = b64_decode(blob["ct"])
                if len(nonce) != _NONCE_LEN or len(ct) > 1_100_000:
                    raise ValueError("corrupt secret blob")
                try:
                    plain = AESGCM(self._dek).decrypt(
                        nonce, ct, name.encode("utf-8"))
                except Exception:
                    # 轮换窗口内尚未重加密的密文：旧 DEK 逐个回退。
                    plain = None
                    for prev_dek in self._dek_prevs:
                        try:
                            plain = AESGCM(prev_dek).decrypt(
                                nonce, ct, name.encode("utf-8"))
                            break
                        except Exception:
                            continue
                    if plain is None:
                        raise
            except Exception:
                raise SecretBackendUnavailable(
                    "secret failed integrity check") from None
            judged = secret_value(
                plain.decode("utf-8"), allow_empty=True)
            if judged is None:
                raise SecretBackendUnavailable(
                    "secret failed integrity check")
            return judged

    def delete(self, name: str) -> bool:
        name = secret_name(name)
        if name is None:
            return False
        with _master_write_lock(self._master_path()):
            self._refresh_master_if_changed()
            path = self._secret_path(name)
            existed = os.path.exists(path)
            if existed:
                os.remove(path)
            meta_path = self._ownership_path(name)
            if os.path.exists(meta_path):
                os.remove(meta_path)
            return existed

    def list(self, space_id: Any = UNSCOPED) -> List[str]:
        with _master_write_lock(self._master_path()):
            self._refresh_master_if_changed()
            out: List[str] = []
            seen = set()
            visited = 0
            with os.scandir(self._storage_dir) as entries:
                for entry in entries:
                    visited += 1
                    if visited > 20000 or len(out) >= 10000:
                        break
                    fname = entry.name
                    if fname.endswith(".bin"):
                        stem = fname[: -len(".bin")]
                        try:
                            name = _filename_to_name(stem)
                        except Exception:
                            continue
                        # Only the canonical filename spelling lists:
                        # a shadow non-canonical file decoding to the
                        # same name is unreachable by get/delete and
                        # must not list as a live secret (d).
                        if _name_to_filename(name) != stem:
                            continue
                        judged = secret_name(name)
                        if name not in seen and judged == name \
                                and self._check_visible(name, space_id):
                            seen.add(name)
                            out.append(name)
            return out

    def health(self) -> bool:
        if self._dek is None:
            return False
        try:
            with _master_write_lock(self._master_path()):
                self._refresh_master_if_changed()
        except Exception:
            return False
        return os.access(self._storage_dir, os.W_OK)

    # --- rotation / re-key (recoverable) -----------------------------------
    def rotate(
        self,
        new_passphrase: Optional[str] = None,
        new_key_file: Optional[str] = None,
    ) -> None:
        """Re-key the store. Existing secrets stay readable afterwards.

        Decrypts everything into memory first, derives a new DEK + KEK,
        persists master.kek carrying the old DEK(s) wrapped under the
        NEW KEK (prev_wrapped_deks), then re-encrypts every blob and
        finally rewrites master.kek without the prev window. A crash
        or failure at any point leaves every blob readable with the
        new credentials (new DEK, or prev fallback for blobs not yet
        re-encrypted); retrying rotate() completes and clears the
        window. Previously master was swapped first with no prev
        window, so a mid-rotation failure stranded not-yet-rewritten
        blobs under a DEK nothing could unwrap any more.
        """
        if self._dek is None:
            raise SecretBackendUnavailable("store not initialised")
        if new_passphrase is not None and secret_passphrase(
                new_passphrase, new=True) is None:
            raise SecretBackendUnavailable("invalid new master passphrase")
        if new_key_file is not None and secret_path(new_key_file) is None:
            raise SecretBackendUnavailable("invalid new key file")
        new_key_file = (secret_path(new_key_file)
                        if new_key_file is not None else None)
        master_path = self._master_path()
        with _master_write_lock(master_path):
            # 先刷新：轮换前创建的旧实例若口令已被换掉在此 fail-closed，
            # 同口令则采纳新 DEK/prev 窗口再轮换，不拿旧 snapshot 覆盖。
            self._refresh_master_if_changed()
            old_passphrase, old_key_file = self._passphrase, self._key_file
            old_dek = self._dek
            old_prevs = list(self._dek_prevs)
            snapshot: Dict[str, str] = {}
            for name in self.list():
                value = self.get(name)
                if value is None:
                    continue
                snapshot[name] = value
            self._passphrase = (secret_passphrase(new_passphrase)
                                if new_passphrase is not None else None)
            self._key_file = new_key_file
            try:
                # 先解析新 KEK（非 32 字节 key 文件在此拒绝）再换 DEK：
                # 解析失败时旧 DEK/旧配置原样保留，活库仍可用。
                kek, kek_kind, salt = self._resolve_kek()
                self._dek = secrets.token_bytes(32)
                self._dek_prevs = [old_dek] + old_prevs
                self._wrap_and_persist_master(
                    kek, kek_kind, salt, prev_deks=self._dek_prevs)
            except Exception:
                # Roll the config back so the live store stays usable.
                self._passphrase, self._key_file = old_passphrase, old_key_file
                self._dek = old_dek
                self._dek_prevs = old_prevs
                raise
            for name, value in snapshot.items():
                self.set(name, value)
            # 全部重加密完成：关 prev 窗口，master 只留新 DEK。
            self._wrap_and_persist_master(kek, kek_kind, salt)
            self._dek_prevs = []


# --------------------------------------------------------------------------- #
# Vault-backed store (fail-closed; only used when Vault is online)
# --------------------------------------------------------------------------- #
class VaultSecretStore(SecretStore):
    """Thin fail-closed wrapper around the Vault KV engine.

    If Vault is not connected this backend refuses every operation rather than
    silently caching plaintext.
    """

    backend_name = "vault"
    _PREFIX = "liuhao/secrets/"  # RENAME-KEEP: Vault KV 持久命名空间，改名会丢旧密钥，待协调员裁定

    def __init__(self, client) -> None:
        self._client = client
        if not self._connected():
            raise SecretBackendUnavailable(
                "Vault secret backend requested but Vault is not connected"
            )

    def _connected(self) -> bool:
        try:
            return getattr(self._client, "connected", False) is True
        except Exception:
            return False

    _OWNERSHIP_SUFFIX = ".__ownership__"

    def _p(self, name: str) -> str:
        return self._PREFIX + name

    def _validate_name(self, name: str) -> None:
        # 归属键与值键同命名空间：以归属后缀结尾的密钥名会与另一
        # 密钥的归属记录碰撞（读到归属 JSON、list 被过滤），拒绝。
        secret_name_or_raise(name)

    def get_ownership(self, name: str) -> Dict[str, Any]:
        name = secret_name(name)
        if name is None:
            return {"scope": "corrupt", "space_id": None,
                    "company_id": None, "agent_id": None,
                    "isolated": True}
        return ownership_view(self._read_ownership(name))

    def set_ownership(self, name: str, ownership: Any) -> Dict[str, Any]:
        name = secret_name_or_raise(name)
        meta = normalize_ownership(ownership)
        self._write_ownership(name, meta)
        return ownership_view(meta)

    def _read_ownership(self, name: str) -> Optional[Dict[str, str]]:
        try:
            data = self._client.read_secret(self._p(name + self._OWNERSHIP_SUFFIX))
        except Exception:
            return {"space_id": "\x00corrupt-ownership"}
        if not data:
            return None
        try:
            if type(data) is not dict:
                raise ValueError("ownership shape")
            raw = data.get("value")
            if raw is None:
                return None
            if type(raw) is not str or len(raw) > 65536:
                raise ValueError("ownership shape")
            ok, parsed = strict_json_loads(raw)
            if not ok:
                raise ValueError("ownership shape")
            return normalize_ownership(parsed)
        except Exception:
            return {"space_id": "\x00corrupt-ownership"}

    def _write_ownership(self, name: str,
                         ownership: Optional[Dict[str, str]]) -> None:
        key = self._p(name + self._OWNERSHIP_SUFFIX)
        try:
            if ownership is None:
                # Clear failure leaves the narrower binding in place
                # (fail-closed); only exceptions are neutralised.
                self._client.delete_secret(key)
                return
            written = self._client.write_secret(
                key, {"value": json.dumps(ownership)})
        except SecretBackendUnavailable:
            raise
        except Exception:
            raise SecretBackendUnavailable(
                "failed to write secret ownership to Vault") from None
        if written is not True:
            raise SecretBackendUnavailable(
                "failed to write secret ownership to Vault")

    def get(self, name: str, space_id: Any = UNSCOPED) -> Optional[str]:
        reject_ownership_suffix_name(name)
        name = secret_name(name)
        if name is None:
            return None
        if not self._check_visible(name, space_id):
            return None
        try:
            data = self._client.read_secret(self._p(name))
        except Exception:
            return None
        if type(data) is not dict:
            return None
        return secret_value(data.get("value"), allow_empty=True)

    def set(self, name: str, value: str,
            ownership: Any = PRESERVE_OWNERSHIP) -> None:
        name = secret_name_or_raise(name)
        value = secret_value_or_raise(value)
        meta = None if ownership is PRESERVE_OWNERSHIP else normalize_ownership(ownership)
        try:
            existed = bool(self._client.read_secret(self._p(name)))
        except Exception:
            raise SecretBackendUnavailable(
                "failed to read secret from Vault") from None
        # 写序同本地库：显式绑定先收窄、PRESERVE 新建先清孤儿、
        # 显式清除最后 widen，崩溃窗不暴露新值于旧归属。
        if ownership is not PRESERVE_OWNERSHIP and meta is not None:
            self._write_ownership(name, meta)
        elif ownership is PRESERVE_OWNERSHIP and not existed:
            self._write_ownership(name, None)
        try:
            written = self._client.write_secret(
                self._p(name), {"value": value})
        except Exception:
            raise SecretBackendUnavailable(
                "failed to write secret to Vault") from None
        if written is not True:
            raise SecretBackendUnavailable("failed to write secret to Vault")
        if ownership is not PRESERVE_OWNERSHIP and meta is None:
            self._write_ownership(name, None)

    def delete(self, name: str) -> bool:
        reject_ownership_suffix_name(name)
        name = secret_name(name)
        if name is None:
            return False
        # 先删值、后删 ownership：值删失败/崩溃时绑定仍在，绝不把
        # Space 密钥 widen 成 global_legacy；孤儿 ownership 由下次
        # set（值不存在）清掉。
        try:
            deleted = self._client.delete_secret(self._p(name)) is True
        except Exception:
            return False
        if deleted:
            try:
                self._client.delete_secret(
                    self._p(name + self._OWNERSHIP_SUFFIX))
            except Exception:
                pass  # orphan binding cleared on next set
        return deleted

    def list(self, space_id: Any = UNSCOPED) -> List[str]:
        names: List[str] = []
        visited = [0]

        def walk(prefix: str, rel_base: str, depth: int) -> None:
            if depth > 16 or visited[0] >= 10000:
                return
            try:
                keys = self._client.list_secrets(prefix)
            except Exception:
                return
            if type(keys) not in (list, tuple):
                return
            for key in keys:
                visited[0] += 1
                if visited[0] > 10000:
                    return
                if type(key) is not str or not key or len(key) > 1024:
                    continue
                # 真 Vault KV LIST 返回相对 prefix 的键；离线缓存/
                # 旧假客户端返回全路径。两种都归一。
                rel = key[len(prefix):] if key.startswith(prefix) else key
                if rel.endswith("/"):
                    walk(prefix + rel, rel_base + rel, depth + 1)
                elif rel and not rel.endswith(self._OWNERSHIP_SUFFIX):
                    names.append(rel_base + rel)

        walk(self._PREFIX, "", 0)
        seen = set()
        out = []
        for n in names:
            if len(out) >= 10000:
                break
            if n not in seen and secret_name(n) == n \
                    and self._check_visible(n, space_id):
                seen.add(n)
                out.append(n)
        return out

    def health(self) -> bool:
        return self._connected()


# --------------------------------------------------------------------------- #
# Fail-closed gate
# --------------------------------------------------------------------------- #
def _vault_reachable() -> bool:
    try:
        from src.integrations.vault.client import VaultClient
    except Exception:
        return False
    try:
        client = VaultClient.get_instance()
        return client.connect() is True
    except Exception:
        return False


def require_secret_backend() -> SecretStore:
    """Return a usable secret backend, or fail closed.

    Resolution order:
      1. ``JARVIS_SECRET_MASTER_PASSPHRASE`` -> encrypted local store.
      2. ``JARVIS_SECRET_KEY_FILE`` (exists) -> encrypted local store.
      3. Vault configured & reachable -> Vault store.
      4. ``JARVIS_SECRET_DEV_EPHEMERAL`` -> explicit dev-only in-memory store
         (rejected in production posture: explicit misconfiguration).
      5. otherwise -> encrypted local store with a generated KEK (OS
         keyring first, ``master.key`` 0600 fallback). Fresh installs are
         usable by default; an existing passphrase-protected store still
         raises ``SecretBackendUnavailable`` here rather than being
         silently replaced (NEVER in-memory plaintext).

    In production (``is_production()``) (1)-(3) and (5) are acceptable --
    (5) is a real AES-GCM store, not an ephemeral fallback; only the dev
    ephemeral store is rejected.
    """
    passphrase = _env_secret_passphrase()
    if passphrase:
        return LocalEncryptedSecretStore(_default_store_dir(), passphrase=passphrase)

    key_file = get_env("JARVIS_SECRET_KEY_FILE")
    if key_file and os.path.exists(key_file):
        return LocalEncryptedSecretStore(
            get_env("JARVIS_SECRET_STORE_DIR") or _default_store_dir(),
            key_file=key_file,
        )

    if _vault_reachable():
        try:
            from src.integrations.vault.client import VaultClient
            return VaultSecretStore(VaultClient.get_instance())
        except Exception as exc:
            logger.warning(
                "Vault backend unavailable: %s", type(exc).__name__)

    if secret_env_flag(get_env("JARVIS_SECRET_DEV_EPHEMERAL")):
        if is_production():
            raise SecretBackendUnavailable(
                "dev ephemeral backend is not permitted in production"
            )
        return InMemorySecretStore()

    # 全新安装默认可用（审计 P1-1）：生成型 KEK 本地加密库，与 model_hub
    # 默认面同一机制（OS 钥匙串优先、master.key 0600 回落）。已有口令
    # 保护库在此仍由 _unwrap_existing 拒绝解锁，绝不另造新库覆盖；
    # 加密库不可用（缺 cryptography/目录不可写）也如实抛
    # SecretBackendUnavailable，不降级明文/内存。
    store_dir = get_env(_STORE_DIR_ENV) or _default_store_dir()
    logger.info(
        "secret backend: local encrypted store with generated KEK at %s "
        "(set JARVIS_SECRET_MASTER_PASSPHRASE for passphrase protection)",
        store_dir,
    )
    return LocalEncryptedSecretStore(store_dir)


_store_singleton: Optional[SecretStore] = None
_store_singleton_lock = threading.Lock()


def get_secret_store() -> SecretStore:
    """Process-wide secret store (fail-closed; raises if unconfigured)."""
    global _store_singleton
    if _store_singleton is None:
        with _store_singleton_lock:
            if _store_singleton is None:
                _store_singleton = require_secret_backend()
    return _store_singleton


def reset_secret_store() -> None:
    """Drop the cached singleton (testing)."""
    global _store_singleton
    with _store_singleton_lock:
        _store_singleton = None
