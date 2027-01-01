"""Backup and restore system for Jarvis AI OS.

Provides comprehensive backup management including:
- Multiple backup types: full, incremental, differential
- Multiple backup sources: config, memory data, knowledge base, user data
- Manual and periodic scheduling
- Backup metadata (timestamp, size, checksum, type, sources)
- Gzip compression support
- Restore capability with integrity verification
- Selective and full restore
- Backup retention policy (count-based and time-based)
- Backup statistics and reporting

Payload encoding is BYTE-ACCURATE: every file is stored as base64 of its
bytes, never as decoded UTF-8 text. The previous text encoding silently
mangled SQLite databases (and their ``-wal``), binary attachments and any
non-UTF-8 file: the backup "succeeded", the damage only surfaced at restore
time. Silent corruption is worse than a failed backup.

SQLite files are not copied byte-for-byte: they are snapshotted with
``VACUUM INTO`` (``src/kernels/audit/durability.py``), which is
transaction-consistent even with an uncheckpointed WAL. Their ``-wal`` /
``-shm`` / ``-journal`` sidecars are deliberately excluded from the archive
and removed on restore, because replaying a stale WAL against a restored
main file corrupts it.
"""
from __future__ import annotations

import base64
import contextlib
import gzip
import hashlib
import json
import logging
import tempfile
import time
import uuid
import zlib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Optional, Tuple

from src.common.byte_format import ByteFormatError, format_byte_size
from src.common.policy_value import EMPTY_OR_DOT_SEGMENTS
from src.common.size_value import size_or_default
from src.common.sqlite_store import SQLITE_MAGIC as _SQLITE_MAGIC  # - 旧名保留
from src.common.sqlite_store import is_sqlite_file as _is_sqlite_file
from src.common.env_file import parse_env_line
from src.common.pagination import clamp_limit
from src.kernels.audit.durability import vacuum_into
from src.common.atomic_write import (
    atomic_write_bytes,
    atomic_write_json,
    atomic_write_text,
    load_json_file,
    read_bounded_bytes,
)
from src.common.base64_codec import b64_decode
from src.common.backup_value import (
    clean_backup_metadata,
    judged_backup_id,
    judged_bool,
    judged_checksum,
    judged_count,
    judged_enum,
    judged_exclude_names,
    judged_flag,
    judged_optional_id,
    judged_optional_path_text,
    judged_size,
    judged_sources,
    judged_text_or_empty,
    judged_timestamp,
)
__all__ = ["_SQLITE_MAGIC"]

logger = logging.getLogger(__name__)


#: 备份归档上限（与 restore 同一口径）：归档文件与解压后 payload
#: 都不得超过 2 GiB。verify/list/CLI 恢复此前整读+无界解压，
#: 一个 gzip bomb 就能把进程内存撑爆；现在全部走同一封顶。
MAX_ARCHIVE_BYTES = 2 * 1024**3


def bounded_gzip_decompress(raw: bytes,
                            limit: int = MAX_ARCHIVE_BYTES) -> bytes:
    """Gzip-decompress ``raw`` refusing output over ``limit`` bytes.

    Multi-member streams are read member by member (same result as
    ``gzip.decompress``); exceeding the limit raises ``ValueError``
    instead of materialising an unbounded payload.
    """
    out = bytearray()
    rest = raw
    while rest:
        inflater = zlib.decompressobj(31)
        chunk = inflater.decompress(rest, limit + 1 - len(out))
        out += chunk
        if len(out) > limit or inflater.unconsumed_tail:
            raise ValueError("backup archive too large")
        if not inflater.eof:
            raise ValueError("truncated gzip stream")
        rest = inflater.unused_data
    return bytes(out)


# =====================================================================
# Byte-accurate file helpers
# =====================================================================

_SQLITE_SIDECAR_SUFFIXES = ("-wal", "-shm", "-journal")


def derive_backup_key(
    passphrase: str,
    salt: bytes,
    iterations: int = 600_000,
) -> bytes:
    """从口令派生 32 字节备份密钥（PBKDF2-HMAC-SHA256）。

    调用方负责保管 ``salt``（与备份文件放在一起即可，它不是密钥）；
    同一口令 + 同一 salt 才能解开。迭代次数 600k 是 OWASP 对 PBKDF2-HMAC-SHA256
    的建议值。``cryptography`` 是 pyproject 已声明的依赖，不引入新依赖。
    """
    from src.common.crypto_value import (
        judged_crypto_bytes, judged_derive_iterations, judged_passphrase_text,
    )

    if judged_passphrase_text(passphrase) is None:
        raise ValueError("derive_backup_key requires a non-empty passphrase")
    salt = judged_crypto_bytes(salt)
    if salt is None or not salt:
        raise ValueError("derive_backup_key requires a non-empty salt")
    if judged_derive_iterations(iterations) is None:
        raise ValueError("derive_backup_key iterations out of range")
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    return PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    ).derive(passphrase.encode("utf-8"))


# LHBAK1/LHBAK2：旧 AES-GCM 格式，只读解密兼容、永不新写。
# 新备份一律 age（src/backup/age_crypto.py 唯一加密权威，2026-12-20）。
_ENCRYPTED_MAGIC = b"LHBAK2"
_LEGACY_ENCRYPTED_MAGIC = b"LHBAK1"
_ENCRYPTED_NONCE_LEN = 12
#: 本程序能读的加密归档魔数全集（新写 LHAGE1，旧 LHBAK1/2 只读）。
SUPPORTED_BACKUP_MAGICS = (b"LHAGE1", _LEGACY_ENCRYPTED_MAGIC, _ENCRYPTED_MAGIC)


class UnsupportedBackupVersionError(ValueError):
    """归档是本程序的备份、但格式版本不受支持（未来/未知版本）。

    与错钥/损坏分开：操作者看到这条应升级程序或回源机用受支持版本
    重新导出，而不是去查密钥。仍是 ValueError，旧调用方的 except
    ValueError 行为不变。
    """


def encrypt_backup_bytes(plaintext: bytes, key: bytes) -> bytes:
    """age 加密一段备份字节流（key 为 32 字节种子，编码成 age 身份）。"""
    if len(key) != 32:
        raise ValueError("backup encryption key must be 32 bytes (age seed)")
    from src.backup.age_crypto import encrypt_age_bytes, identity_from_seed

    return encrypt_age_bytes(plaintext, identity_from_seed(key))


#: 流式备份的写块大小（256KB）：归档写、base64、加密三处共用。
_BACKUP_STREAM_CHUNK = 256 * 1024


def encrypt_backup_stream(src: "BinaryIO", key: bytes, dest: "BinaryIO") -> int:
    """流式 age 加密（分块逐块 age 加密，见 age_crypto）。"""
    if len(key) != 32:
        raise ValueError("backup encryption key must be 32 bytes (age seed)")
    from src.backup.age_crypto import encrypt_age_stream, identity_from_seed

    return encrypt_age_stream(src, identity_from_seed(key), dest)


@contextlib.contextmanager
def _archive_sink(plain: "BinaryIO", compress: bool, level: int):
    """归档 JSON 的写口：压缩时套一层 gzip，否则直写。"""
    if compress:
        gz = gzip.GzipFile(fileobj=plain, mode="wb", compresslevel=level)
        try:
            yield gz
        finally:
            gz.close()
    else:
        yield plain


def decrypt_backup_bytes(blob: bytes, key: bytes) -> bytes:
    """解密备份字节流：age 新格式走 age_crypto；LHBAK1/LHBAK2 旧
    AES-GCM 格式只读兼容（永不新写）。错钥/损坏一律 ValueError。"""
    if len(key) != 32:
        raise ValueError("backup encryption key must be 32 bytes (age seed)")
    from src.backup.age_crypto import decrypt_age_bytes, identity_from_seed, is_age_blob

    if is_age_blob(blob):
        return decrypt_age_bytes(blob, identity_from_seed(key))
    # 坏版本先于长度/密钥判定：LHAGE2/LHBAK9 这类"本程序的备份但
    # 版本不认识"必须报版本不支持，绝不误报成错钥（database-
    # 164e1338ac8c 演练实测：旧口径把未来版本说成 encryption_key
    # missing or wrong，操作者会被误导去查钥匙）。
    magic6 = blob[:6] if isinstance(blob, (bytes, bytearray)) else b""
    if (len(magic6) == 6 and magic6[:5] in (b"LHAGE", b"LHBAK")
            and magic6[5:6].isdigit()
            and bytes(magic6) not in SUPPORTED_BACKUP_MAGICS):
        raise UnsupportedBackupVersionError(
            "unsupported backup format version "
            f"{bytes(magic6).decode('ascii')!r} (supported: "
            + ", ".join(m.decode("ascii") for m in SUPPORTED_BACKUP_MAGICS)
            + "); upgrade Jarvis or re-export with a supported version, "
            "existing data was not modified")
    if len(blob) < len(_ENCRYPTED_MAGIC) + _ENCRYPTED_NONCE_LEN + 16:
        raise ValueError("not an encrypted backup blob (too short or bad magic)")
    magic = blob[: len(_ENCRYPTED_MAGIC)]
    if magic == _ENCRYPTED_MAGIC:
        aad = _ENCRYPTED_MAGIC
    elif magic == _LEGACY_ENCRYPTED_MAGIC:
        aad = None
    else:
        raise ValueError("not an encrypted backup blob (bad magic)")
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    nonce = blob[len(_ENCRYPTED_MAGIC): len(_ENCRYPTED_MAGIC) + _ENCRYPTED_NONCE_LEN]
    try:
        return AESGCM(key).decrypt(
            nonce, blob[len(_ENCRYPTED_MAGIC) + _ENCRYPTED_NONCE_LEN:], aad)
    except InvalidTag as exc:
        raise ValueError(
            "cannot decrypt backup: wrong key or corrupted archive"
        ) from exc


def _is_sqlite_sidecar(path: Path) -> bool:
    """True iff ``path`` is a ``-wal``/``-shm``/``-journal`` of a SQLite DB."""
    for suffix in _SQLITE_SIDECAR_SUFFIXES:
        if path.name.endswith(suffix):
            base = path.with_name(path.name[: -len(suffix)])
            return base.exists() and _is_sqlite_file(base)
    return False


def safe_join(root: Path, rel: str) -> Path:
    """把归档内相对路径钉在 ``root`` 内，拒绝路径穿越。

    归档是不可信输入（可能被篡改/来自别机）：``../``、绝对路径、盘符
    路径都必须在写盘前拒绝，否则一份坏包能把文件写到数据目录之外。
    返回未解析的拼接路径（保留符号链接语义给调用方），但用 resolve
    校验最终落点仍在 root 内（挡符号链接组件逃逸）。
    """
    raw = str(rel or "").replace("\\", "/")
    if not raw or raw.startswith("/") or ":" in raw.split("/")[0]:
        raise ValueError("backup entry path escapes target")
    parts = [seg for seg in raw.split("/") if seg not in EMPTY_OR_DOT_SEGMENTS]
    if not parts or any(seg == ".." for seg in parts):
        raise ValueError("backup entry path escapes target")
    root_resolved = Path(root).resolve()
    candidate = root_resolved.joinpath(*parts)
    if candidate != root_resolved and root_resolved not in candidate.parents:
        raise ValueError("backup entry path escapes target")
    return Path(root).joinpath(*parts)


#: 模型 Key 材料：**永不进入任何备份包**（2026-11-15 起的规矩「备份不带 Key，
#: 换电脑重新填」）。走查时按文件名直接跳过——不管它在哪个目录、加密与否。
#: ``model_config.key`` 是模型主密钥（能解开全部 ``api_key_enc``）；
#: ``model_registry.sqlite3`` 是 B23 前的旧注册表：主表已迁 Hub DB
#: （``model_hub.db`` 只含 ``credential_ref`` 引用、无材料，可随包），
#: 旧文件在凭证被拦时仍可能留 ``api_key_enc`` 密文，继续永不入包。
#: ``master.key`` / ``master.kek`` 是 ``src/security/secret_store.py``
#: 本地加密保管库的 KEK 材料（S3-3 核验补入）：保管库的密文 ``*.bin``
#: 一旦与 KEK 同包，等于明文随备份走——KEK 永不入包，密文失去 KEK
#: 只是不可解的随机字节。
_NEVER_ARCHIVE_BASENAMES = frozenset(
    {"model_config.key", "model_registry.sqlite3", "master.key", "master.kek",
     "backup.key"}
)


def _read_sqlite_snapshot(path: Path) -> bytes:
    """Return a transaction-consistent copy of a SQLite DB as bytes."""
    with tempfile.TemporaryDirectory(prefix="jarvis_backup_snapshot_") as tmp:
        dst = Path(tmp) / "snapshot.db"
        vacuum_into(str(path), str(dst), allow_writer_fallback=True)
        return read_bounded_bytes(dst, MAX_ARCHIVE_BYTES)


# =====================================================================
# Machine-bound key material inside migration archives
# =====================================================================
#
# 换机迁移包必须能跨机器恢复，而 DPAPI 密文只有原机/原用户能解。因此：
#
# * **导出**：把 ``integrity.key`` 与 ``app.env`` 里的 JWT 密钥解包成原始材料
#  再封进口令加密包——包里不再出现 ``JARVIS-DPAPI-1:`` 密文；模型 Key 文件
#  （``model_config.key``、``model_registry.sqlite3``）**不进任何备份包**
#  （2026-11-15 起的规矩；换机后 Key 到「设置 → 模型与 Key」重新填），
#  走查时直接跳过，不进 ``extract_machine_bound_material``；
# * **恢复**：用目标机 DPAPI 重新包裹，落盘形态与首次启动生成的一致；
# * 只有确实解包过的条目才打 ``machine_bound`` 标记，历史明文/旧归档不受影响。

#: app.env 里可能承载 JWT 签名密钥的变量名（与 jwt_handler 保持同源）。
_JWT_SECRET_ENV_NAMES_FALLBACK = (
    "JARVIS_JWT_SECRET", "JWT_SECRET_KEY", "JWT_SECRET",
)

_RESTORE_DPAPI_UNAVAILABLE_TEXT = (
    "恢复失败：目标机无法使用 Windows DPAPI，密钥不能重新绑定本机。"
    "本次未写入任何文件，已有文件未被覆盖。"
    "请在 Windows 上以当前用户运行，或先修复/安装 pywin32 后再恢复。"
)


def _dpapi_purpose_for(basename: str) -> Optional[bytes]:
    if basename == "model_config.key":
        from src.ai.model_config import KEY_DPAPI_PURPOSE

        return KEY_DPAPI_PURPOSE
    if basename == "integrity.key":
        from src.common.integrity_key import INTEGRITY_DPAPI_PURPOSE

        return INTEGRITY_DPAPI_PURPOSE
    return None


def _jwt_dpapi_purpose() -> bytes:
    from src.security.jwt_handler import JWT_SECRET_DPAPI_PURPOSE

    return JWT_SECRET_DPAPI_PURPOSE


def _jwt_secret_env_names() -> Tuple[str, ...]:
    try:
        from src.security.jwt_handler import JWT_SECRET_ENV, JWT_SECRET_ENV_ALIASES

        return (JWT_SECRET_ENV, *JWT_SECRET_ENV_ALIASES)
    except Exception:  # noqa: BLE001 - jwt 未安装时仍按已知变量名处理
        return _JWT_SECRET_ENV_NAMES_FALLBACK


def _env_secret_names() -> Tuple[str, ...]:
    """app.env 里需要目标机 DPAPI 重绑的变量：JWT 密钥 + 会话密钥。"""
    try:
        from src.security.app_env_secrets import SECRET_KEY_ENV

        return (*_jwt_secret_env_names(), SECRET_KEY_ENV)
    except Exception:  # noqa: BLE001 - 模块缺失时仍按已知变量名处理
        return (*_jwt_secret_env_names(), "SECRET_KEY")


def _env_secret_purpose(name: str) -> bytes:
    """按变量名选 DPAPI 熵：不同用途的密钥密文不可互换。"""
    try:
        from src.security.app_env_secrets import (
            SECRET_KEY_DPAPI_PURPOSE,
            SECRET_KEY_ENV,
        )

        if str(name) == SECRET_KEY_ENV:
            return SECRET_KEY_DPAPI_PURPOSE
    except Exception:  # noqa: BLE001
        if str(name) == "SECRET_KEY":
            return b"secret-key-v1"
    return _jwt_dpapi_purpose()


def _extract_env_secrets(raw: bytes) -> Tuple[bytes, Optional[Dict[str, Any]]]:
    """把 app.env 里的密钥密文还原成明文；返回 ``(内容, 标记)``。

    覆盖 JWT 签名密钥与 ``SECRET_KEY``：两者都用各自用途的 DPAPI 熵包裹，
    导出时都必须解成原始材料，否则换机恢复后目标机解不开。
    """
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw, None
    names = _env_secret_names()
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    extracted: List[str] = []
    from src.security.encryption import is_machine_bound_payload, unwrap_machine_bound

    for index, line in enumerate(lines):
        parsed = parse_env_line(line.rstrip("\r\n"))
        if parsed is None:
            continue
        name, value = parsed
        if name not in names:
            continue
        if not is_machine_bound_payload(value):
            continue
        try:
            plain, _mode = unwrap_machine_bound(
                value.encode("utf-8"), purpose=_env_secret_purpose(name)
            )
        except Exception as exc:  # noqa: BLE001 - MachineBoundKeyError/损坏
            raise ValueError(
                f"导出失败：app.env 里的 {name} 无法在本机解包，"
                "无法生成可跨机器恢复的备份包。本次未写出任何归档；"
                "请先在原机修复/迁移密钥后再导出，或改用「账号备份」导出。\n"
                f"{exc}"
            ) from None
        lines[index] = f"{name}={plain.decode('utf-8', 'ignore')}{newline}"
        extracted.append(name)
    if not extracted:
        return raw, None
    return "".join(lines).encode("utf-8"), {"env": extracted}


def extract_machine_bound_material(
    basename: str, raw: bytes
) -> Tuple[bytes, Optional[Dict[str, Any]]]:
    """导出：把本机密钥密文还原成原始材料。

    返回 ``(内容, 标记)``；``标记`` 为 ``None`` 表示该文件不含机器绑定密钥
    （历史明文/普通文件原样保留）。
    """
    from src.security.encryption import (
        MachineBoundKeyError,
        is_machine_bound_payload,
        unwrap_machine_bound,
    )

    purpose = _dpapi_purpose_for(basename)
    if purpose is not None:
        if not is_machine_bound_payload(raw):
            return raw, None
        try:
            plain, _mode = unwrap_machine_bound(raw, purpose=purpose)
        except MachineBoundKeyError as exc:
            raise ValueError(
                f"导出失败：{basename} 里的密钥无法在本机解包，"
                "无法生成可跨机器恢复的备份包。本次未写出任何归档；"
                "请先在原机修复/迁移密钥后再导出，或改用「账号备份」导出。\n"
                f"{exc}"
            ) from None
        return plain, {"file": basename}
    if basename == "app.env":
        return _extract_env_secrets(raw)
    return raw, None


def restore_machine_bound_material(
    basename: str, raw: bytes, marker: Dict[str, Any]
) -> bytes:
    """恢复：按标记用目标机 DPAPI 重新包裹；不可用时抛中文 ``ValueError``。"""
    if not marker:
        return raw
    from src.security.encryption import (
        MachineBoundKeyError,
        is_machine_bound_payload,
        wrap_machine_bound,
    )

    file_name = str(marker.get("file") or "")
    if file_name:
        if is_machine_bound_payload(raw):
            return raw  # 旧归档已经包裹过，不重复包裹
        purpose = _dpapi_purpose_for(file_name) or _dpapi_purpose_for(basename)
        if purpose is None:
            return raw
        try:
            return wrap_machine_bound(raw, purpose=purpose)
        except MachineBoundKeyError:
            raise ValueError(_RESTORE_DPAPI_UNAVAILABLE_TEXT) from None

    env_names = marker.get("env")
    if not isinstance(env_names, list) or not env_names:
        return raw
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw
    wanted = set(str(name) for name in env_names)
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    rewrapped = False
    for index, line in enumerate(lines):
        parsed = parse_env_line(line.rstrip("\r\n"))
        if parsed is None:
            continue
        name, value = parsed
        if name not in wanted or is_machine_bound_payload(value):
            continue
        try:
            wrapped = wrap_machine_bound(
                value.encode("utf-8"), purpose=_env_secret_purpose(name)
            ).decode("ascii")
        except MachineBoundKeyError:
            raise ValueError(_RESTORE_DPAPI_UNAVAILABLE_TEXT) from None
        lines[index] = f"{name}={wrapped}{newline}"
        rewrapped = True
    return "".join(lines).encode("utf-8") if rewrapped else raw


# =====================================================================
# Enums & Data Classes
# =====================================================================


class BackupType(str, Enum):
    """Types of backup strategies."""

    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"


class BackupSource(str, Enum):
    """Categories of data that can be backed up."""

    CONFIG = "config"
    MEMORY_DATA = "memory_data"
    KNOWLEDGE_BASE = "knowledge_base"
    USER_DATA = "user_data"


class BackupStatus(str, Enum):
    """Status of a backup operation."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    VERIFIED = "verified"


class RestoreStatus(str, Enum):
    """Status of a restore operation."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    VERIFIED = "verified"


class RetentionPolicyType(str, Enum):
    """Types of retention policies."""

    COUNT_BASED = "count_based"
    TIME_BASED = "time_based"
    BOTH = "both"


@dataclass
class BackupRetentionPolicy:
    """Backup retention policy configuration.

    Attributes:
        policy_type: How retention is determined.
        max_backups: Maximum number of backups to keep (count-based).
        max_age_days: Maximum age in days (time-based).
        always_keep_full: Whether to always keep at least one full (non-incremental) file-level archive.
    """

    # Wave 5 卫生②裁定：默认与自动备份实现口径统一（7 天/7 份双上限，
    # 见 auto_backup.AUTO_BACKUP_RETENTION_DAYS / AUTO_BACKUP_MAX_BACKUPS）。
    # 旧默认 10 份/30 天仅计数与实现口径并存、易误读；恢复前快照的
    # 3 份/30 天是显式传参，不受此默认影响。调用方仍可显式覆盖。
    policy_type: RetentionPolicyType = RetentionPolicyType.BOTH
    max_backups: int = 7
    max_age_days: int = 7
    always_keep_full: bool = True

    def __post_init__(self) -> None:
        policy_type = judged_enum(self.policy_type, RetentionPolicyType)
        max_backups = judged_count(self.max_backups)
        max_age_days = judged_count(self.max_age_days)
        always_keep_full = judged_bool(self.always_keep_full)
        # 0 合法：条数/天数上限 0 = 全删（always_keep_full 仍保最新全量）
        if (policy_type is None or max_backups is None
                or max_age_days is None or always_keep_full is None):
            raise ValueError("invalid retention policy shape")
        self.policy_type = policy_type
        self.max_backups = max_backups
        self.max_age_days = max_age_days
        self.always_keep_full = always_keep_full


@dataclass
class BackupMetadata:
    """Metadata for a single backup.

    Attributes:
        backup_id: Unique backup identifier.
        backup_type: Type of backup.
        sources: List of data sources included.
        timestamp: Unix timestamp of when the backup was created.
        size_bytes: Total size of the backup in bytes.
        checksum: SHA-256 checksum of the backup data.
        compressed: Whether compression was applied.
        encrypted: Whether encryption was applied.
        status: Current backup status.
        file_path: Path to the backup file on disk.
        parent_backup_id: ID of parent backup (for incremental/differential).
        description: Human-readable description.
        metadata: Additional arbitrary metadata.
    """

    backup_id: str
    backup_type: BackupType
    sources: List[BackupSource]
    timestamp: float
    size_bytes: int = 0
    checksum: str = ""
    compressed: bool = False
    encrypted: bool = False
    status: BackupStatus = BackupStatus.PENDING
    file_path: Optional[str] = None
    parent_backup_id: Optional[str] = None
    description: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        backup_id = judged_backup_id(self.backup_id)
        backup_type = judged_enum(self.backup_type, BackupType)
        sources = judged_sources(self.sources, BackupSource)
        timestamp = judged_timestamp(self.timestamp)
        size_bytes = judged_size(self.size_bytes)
        checksum = judged_checksum(self.checksum)
        compressed = judged_bool(self.compressed)
        encrypted = judged_bool(self.encrypted)
        status = judged_enum(self.status, BackupStatus)
        file_path = judged_optional_path_text(self.file_path)
        parent_backup_id = judged_optional_id(self.parent_backup_id)
        if (backup_id is None or backup_type is None or sources is None
                or timestamp is None or size_bytes is None
                or checksum is None or compressed is None
                or encrypted is None or status is None
                or file_path is False or parent_backup_id is False
                or not isinstance(self.metadata, dict)):
            raise ValueError("invalid backup metadata shape")
        self.backup_id = backup_id
        self.backup_type = backup_type
        self.sources = sources
        self.timestamp = timestamp
        self.size_bytes = size_bytes
        self.checksum = checksum
        self.compressed = compressed
        self.encrypted = encrypted
        self.status = status
        self.file_path = file_path
        self.parent_backup_id = parent_backup_id
        self.description = judged_text_or_empty(self.description)
        self.metadata = clean_backup_metadata(self.metadata)

    @property
    def datetime(self) -> datetime:
        """Return the timestamp as a datetime object."""
        return datetime.fromtimestamp(self.timestamp)

    @property
    def size_human(self) -> str:
        """Return human-readable size string（唯一权威 byte_format/rich）。"""
        try:
            return format_byte_size(self.size_bytes, decimals=2)
        except ByteFormatError:
            return "未知"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a serialisable dictionary（变异后垃圾清洗不骑行）。"""
        backup_type = judged_enum(self.backup_type, BackupType)
        sources = judged_sources(self.sources, BackupSource)
        status = judged_enum(self.status, BackupStatus)
        file_path = judged_optional_path_text(self.file_path)
        parent_backup_id = judged_optional_id(self.parent_backup_id)
        return {
            "backup_id": judged_backup_id(self.backup_id) or "",
            "backup_type": backup_type.value if backup_type else BackupType.FULL.value,
            "sources": [s.value for s in sources] if sources is not None else [],
            "timestamp": judged_timestamp(self.timestamp) or 0.0,
            "size_bytes": judged_size(self.size_bytes) or 0,
            "checksum": judged_checksum(self.checksum) or "",
            "compressed": judged_flag(self.compressed),
            "encrypted": judged_flag(self.encrypted),
            "status": status.value if status else BackupStatus.FAILED.value,
            "file_path": file_path if file_path is not False else None,
            "parent_backup_id": (
                parent_backup_id if parent_backup_id is not False else None),
            "description": judged_text_or_empty(self.description),
            "metadata": clean_backup_metadata(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BackupMetadata":
        """从 sidecar 元数据（``<backup_id>.meta.json``）重建。

        缺字段时按默认值补；``backup_id`` 缺失时直接报错 —— 没有 ID 的
        sidecar 没法认领，不猜。
        """
        if not isinstance(data, dict) or not isinstance(
                data.get("metadata", {}), dict):
            raise ValueError("invalid backup metadata shape")
        file_path = judged_optional_path_text(data.get("file_path"))
        parent_backup_id = judged_optional_id(data.get("parent_backup_id"))
        return cls(
            backup_id=data["backup_id"],
            backup_type=data.get("backup_type", BackupType.FULL.value),
            sources=data.get("sources", []),
            timestamp=data.get("timestamp", 0.0),
            # 存量坏尺寸（负/bool/inf/垃圾）归 0，不崩不毒化统计
            size_bytes=size_or_default(data.get("size_bytes"), 0),
            # 坏 checksum 归空：校验必失败，绝不假装校验得过
            checksum=judged_checksum(data.get("checksum", "")) or "",
            # 假值串绝不真值读：只有真 True 才是已压缩/已加密
            compressed=judged_flag(data.get("compressed", False)),
            encrypted=judged_flag(data.get("encrypted", False)),
            status=data.get("status", BackupStatus.COMPLETED.value),
            file_path=file_path if file_path is not False else None,
            parent_backup_id=(
                parent_backup_id if parent_backup_id is not False else None),
            description=judged_text_or_empty(data.get("description", "")),
            metadata=data.get("metadata") or {},
        )


@dataclass
class RestoreResult:
    """Result of a restore operation."""

    success: bool
    backup_id: str
    restored_sources: List[BackupSource] = field(default_factory=list)
    total_files_restored: int = 0
    total_bytes_restored: int = 0
    error_message: Optional[str] = None
    duration_seconds: float = 0.0
    status: RestoreStatus = RestoreStatus.COMPLETED

    def __post_init__(self) -> None:
        success = judged_bool(self.success)
        # 失败结果允许空 id（垃圾 id 查找面）；成功必须有真 id
        backup_id = judged_backup_id(self.backup_id)
        if backup_id is None and not (success is False and self.backup_id == ""):
            raise ValueError("invalid restore result shape")
        restored_sources = judged_sources(self.restored_sources, BackupSource)
        total_files = judged_size(self.total_files_restored)
        total_bytes = judged_size(self.total_bytes_restored)
        duration = judged_timestamp(self.duration_seconds)
        status = judged_enum(self.status, RestoreStatus)
        if (success is None or restored_sources is None
                or total_files is None or total_bytes is None
                or duration is None or status is None
                or (self.error_message is not None
                    and not isinstance(self.error_message, str))):
            raise ValueError("invalid restore result shape")
        self.success = success
        self.backup_id = backup_id or ""
        self.restored_sources = restored_sources
        self.total_files_restored = total_files
        self.total_bytes_restored = total_bytes
        self.duration_seconds = duration
        self.status = status

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a serialisable dictionary（变异后垃圾清洗不骑行）。"""
        sources = judged_sources(self.restored_sources, BackupSource)
        status = judged_enum(self.status, RestoreStatus)
        return {
            "success": judged_flag(self.success),
            "backup_id": judged_backup_id(self.backup_id) or "",
            "restored_sources": [s.value for s in sources] if sources else [],
            "total_files_restored": judged_size(self.total_files_restored) or 0,
            "total_bytes_restored": judged_size(self.total_bytes_restored) or 0,
            "error_message": (
                self.error_message if isinstance(self.error_message, str) else None),
            "duration_seconds": judged_timestamp(self.duration_seconds) or 0.0,
            "status": status.value if status else RestoreStatus.FAILED.value,
        }


@dataclass
class BackupStatistics:
    """Aggregate backup statistics."""

    total_backups: int = 0
    total_size_bytes: int = 0
    full_backups: int = 0
    incremental_backups: int = 0
    differential_backups: int = 0
    successful_backups: int = 0
    failed_backups: int = 0
    oldest_backup_timestamp: Optional[float] = None
    newest_backup_timestamp: Optional[float] = None

    def __post_init__(self) -> None:
        for name in ("total_backups", "total_size_bytes", "full_backups",
                     "incremental_backups", "differential_backups",
                     "successful_backups", "failed_backups"):
            judged = judged_size(getattr(self, name))
            if judged is None:
                raise ValueError("invalid backup statistics shape")
            setattr(self, name, judged)
        for name in ("oldest_backup_timestamp", "newest_backup_timestamp"):
            value = getattr(self, name)
            if value is None:
                continue
            judged_ts = judged_timestamp(value)
            if judged_ts is None:
                raise ValueError("invalid backup statistics shape")
            setattr(self, name, judged_ts)

    @property
    def total_size_human(self) -> str:
        """Return human-readable total size（唯一权威 byte_format/rich）。"""
        try:
            return format_byte_size(self.total_size_bytes, decimals=2)
        except ByteFormatError:
            return "未知"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a serialisable dictionary（变异后垃圾清洗不骑行）。"""
        return {
            "total_backups": judged_size(self.total_backups) or 0,
            "total_size_bytes": judged_size(self.total_size_bytes) or 0,
            "total_size_human": self.total_size_human,
            "full_backups": judged_size(self.full_backups) or 0,
            "incremental_backups": judged_size(self.incremental_backups) or 0,
            "differential_backups": judged_size(self.differential_backups) or 0,
            "successful_backups": judged_size(self.successful_backups) or 0,
            "failed_backups": judged_size(self.failed_backups) or 0,
            "oldest_backup_timestamp": judged_timestamp(
                self.oldest_backup_timestamp),
            "newest_backup_timestamp": judged_timestamp(
                self.newest_backup_timestamp),
        }


# =====================================================================
# BackupManager
# =====================================================================


@dataclass
class BackupManager:
    """Backup and restore manager for Jarvis AI OS.

    Handles creating, managing, verifying, and restoring backups of
    various data sources.  Supports compression, encryption flags,
    retention policies, and both full and selective restores.

    Attributes:
        backup_dir: Directory where backup files are stored.
        source_paths: Mapping of backup source types to their filesystem paths.
        backups: Registry of all known backups (by ID).
        retention_policy: Policy for pruning old backups.
        compression_level: Gzip compression level (1-9).
        encryption_enabled: ``True`` 时归档经 age 加密后落盘
            （先 gzip 再加密）。必须同时提供 ``encryption_key``（32 字节），
            否则 ``create_backup`` 拒绝写入；只有 ``encryption_key`` 而未开启
            亦拒绝，避免"带了密钥却写了明文"的误解。密钥由调用方保管，
            可用 ``derive_backup_key(passphrase, salt)`` 从口令派生。
        exclude_names: 备份源目录顶层要跳过的文件/目录名（例如自动备份
            时跳过 ``backups`` 与 ``backup.key``，避免备份套备份、把密钥
            随包带走）。只看顶层名，不递归匹配。
    """

    backup_dir: Path
    source_paths: Dict[BackupSource, Path] = field(default_factory=dict)
    backups: Dict[str, BackupMetadata] = field(default_factory=dict)
    retention_policy: BackupRetentionPolicy = field(default_factory=BackupRetentionPolicy)
    compression_level: int = 6
    encryption_enabled: bool = False
    encryption_key: Optional[bytes] = None
    exclude_names: frozenset = frozenset()

    def _require_encryption_key(self) -> bytes:
        """加密备份的密钥门禁：缺密钥 / 错长度一律拒绝，绝不写明文。"""
        if self.encryption_key is None:
            raise ValueError(
                "encryption_enabled=True requires encryption_key (32 bytes): "
                "pass encryption_key=derive_backup_key(passphrase, salt), "
                "or use scripts/ops/backup.py for passphrase-based archives."
            )
        if len(self.encryption_key) != 32:
            raise ValueError("encryption_key must be 32 bytes (age seed)")
        return self.encryption_key

    def _decrypt_blob(self, raw: bytes, meta: "BackupMetadata") -> bytes:
        """按元数据把归档字节流还原成压缩/明文 JSON（加密时先解密）。"""
        if not judged_flag(meta.encrypted):
            return raw
        key = self._require_encryption_key()
        return decrypt_backup_bytes(raw, key)

    def __post_init__(self) -> None:
        backup_dir = judged_optional_path_text(self.backup_dir)
        if backup_dir is False or backup_dir is None:
            raise ValueError("invalid backup manager shape")
        if not isinstance(self.source_paths, dict):
            raise ValueError("invalid backup manager shape")
        source_paths: Dict[BackupSource, Path] = {}
        for key, value in self.source_paths.items():
            source = judged_enum(key, BackupSource)
            path_text = judged_optional_path_text(value)
            if source is None or path_text is False or path_text is None:
                raise ValueError("invalid backup manager shape")
            source_paths[source] = Path(path_text)
        if not isinstance(self.backups, dict):
            raise ValueError("invalid backup manager shape")
        if not isinstance(self.retention_policy, BackupRetentionPolicy):
            raise ValueError("invalid backup manager shape")
        compression_level = judged_count(self.compression_level)
        if compression_level is None or not 1 <= compression_level <= 9:
            raise ValueError("invalid backup manager shape")
        encryption_enabled = judged_bool(self.encryption_enabled)
        if encryption_enabled is None:
            raise ValueError("invalid backup manager shape")
        if self.encryption_key is not None and not isinstance(
                self.encryption_key, (bytes, bytearray)):
            raise ValueError("invalid backup manager shape")
        exclude_names = judged_exclude_names(self.exclude_names)
        if exclude_names is None:
            raise ValueError("invalid backup manager shape")
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self.source_paths = source_paths
        self.compression_level = compression_level
        self.encryption_enabled = encryption_enabled
        if isinstance(self.encryption_key, bytearray):
            self.encryption_key = bytes(self.encryption_key)
        self.exclude_names = exclude_names
        # 本次备份跳过的模型 Key 文件数（``_NEVER_ARCHIVE_BASENAMES``）；
        # 每次 ``create_backup`` 开始时清零，供 CLI 回执如实上报。
        self._excluded_key_files = 0
        # 注册表原来是纯内存：进程重启后旧备份认不出来。构建时读回
        # sidecar（<backup_id>.meta.json）重建，空目录时什么都不做。
        self.scan_backup_dir()

    def scan_backup_dir(self) -> int:
        """读回 sidecar 元数据，重建重启后丢失的备份注册表。

        只认磁盘上归档文件还在的备份；sidecar 损坏、归档已删时跳过并记
        一条日志，不让一个坏文件拖垮整次扫描。返回新认回的备份数。
        """
        found = 0
        for sidecar in sorted(self.backup_dir.glob("*.meta.json")):
            try:
                data = load_json_file(sidecar)
                meta = BackupMetadata.from_dict(data)
            except Exception:  # noqa: BLE001 - 坏 sidecar 只跳过
                logger.warning("跳过损坏的备份元数据：%s", sidecar.name)
                continue
            if meta.backup_id in self.backups:
                continue
            if not meta.file_path or not Path(meta.file_path).exists():
                continue
            self.backups[meta.backup_id] = meta
            found += 1
        return found

    def _write_sidecar(self, meta: "BackupMetadata") -> None:
        """把备份元数据写成 ``<backup_id>.meta.json``（与归档同目录）。

        注册表是内存态，重启就丢；sidecar 是重启后认回旧备份的唯一依据。
        """
        sidecar = self.backup_dir / f"{meta.backup_id}.meta.json"
        atomic_write_json(sidecar, meta.to_dict())

    # ------------------------------------------------------------------
    # Backup creation
    # ------------------------------------------------------------------

    def create_backup(
        self,
        backup_type: BackupType = BackupType.FULL,
        sources: Optional[List[BackupSource]] = None,
        description: str = "",
        compress: bool = True,
        parent_backup_id: Optional[str] = None,
    ) -> BackupMetadata:
        """Create a new backup.

        Args:
            backup_type: Type of backup to create.
            sources: Sources to include (defaults to all configured sources).
            description: Optional description.
            compress: Whether to compress the backup with gzip.
            parent_backup_id: Parent backup ID (for incremental/differential).

        Returns:
            ``BackupMetadata`` for the created backup.
        """
        # 本次跳过的模型 Key 文件数从 0 开始计。
        self._excluded_key_files = 0
        judged_type = judged_enum(backup_type, BackupType)
        if judged_type is None or judged_bool(compress) is None:
            raise ValueError("invalid backup creation shape")
        backup_type = judged_type
        if sources is None:
            sources = list(self.source_paths.keys())
        else:
            judged = judged_sources(sources, BackupSource)
            if judged is None:
                raise ValueError("invalid backup creation shape")
            sources = judged

        # 加密是真实落盘的 age，不是只改元数据的 flag：缺密钥或
        # 密钥长度不对时直接拒绝，绝不写出"标称已加密的明文"。
        encryption_key: Optional[bytes] = None
        if self.encryption_enabled:
            encryption_key = self._require_encryption_key()
        elif self.encryption_key is not None:
            raise ValueError(
                "encryption_key is set but encryption_enabled=False: refusing to "
                "write a plaintext archive while a key is configured."
            )

        backup_id = f"backup_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        timestamp = time.time()

        meta = BackupMetadata(
            backup_id=backup_id,
            backup_type=backup_type,
            sources=sources,
            timestamp=timestamp,
            compressed=compress,
            encrypted=self.encryption_enabled,
            status=BackupStatus.IN_PROGRESS,
            description=description,
            parent_backup_id=parent_backup_id,
            metadata={"encryption_format": "age"} if self.encryption_enabled else {},
        )

        backup_path = self.backup_dir / backup_id
        if self.encryption_enabled:
            backup_path = backup_path.with_suffix(".enc")
        elif compress:
            backup_path = backup_path.with_suffix(".tar.gz")
        else:
            backup_path = backup_path.with_suffix(".tar")

        meta.file_path = str(backup_path)
        self.backups[backup_id] = meta

        try:
            # 增量/差异：先定父备份与父清单（没有可用父清单时回落全量，
            # 如实记在 meta.metadata 里，不静默当增量）。
            parent_manifest: Optional[Dict[str, Any]] = None
            parent_meta: Optional[BackupMetadata] = None
            if backup_type in (BackupType.INCREMENTAL, BackupType.DIFFERENTIAL):
                parent_meta = self._resolve_incremental_parent(
                    backup_type, parent_backup_id
                )
                if parent_meta is not None:
                    parent_manifest = self._read_manifest_sidecar(
                        parent_meta.backup_id
                    )
                if parent_manifest is None:
                    meta.metadata["incremental_fallback"] = (
                        "full_no_parent_manifest"
                    )
                    logger.warning(
                        "增量备份 %s 无可用父清单，回落全量", backup_id
                    )

            # 流式写归档（FULLMARKS 泄漏修复）：JSON 信封逐段写进临时
            # 文件（先 gzip 再加密，与旧路顺序一致），全程只留分块缓冲；
            # 旧路整份 dict + json.dumps + gzip.compress + 加密四份同持，
            # 40MB 归档峰值约 +250MB。归档 JSON 本身改紧凑格式（旧
            # indent=2 只影响空白，json.loads 恢复不受影响）；归档结构
            # （data/<source>/{exists,type,files:{rel: entry}}、条目字段）
            # 与旧路逐字一致，旧归档与旧恢复代码均可互通。
            manifest_files: Dict[str, Dict[str, Any]] = {}
            with tempfile.TemporaryFile() as plain:
                with _archive_sink(
                    plain, compress, self.compression_level
                ) as out:
                    self._write_backup_envelope_stream(
                        out, backup_id, backup_type, sources, timestamp,
                        description, parent_backup_id, parent_manifest,
                        manifest_files,
                    )
                plain.flush()
                plain.seek(0)
                if encryption_key is not None:
                    with open(backup_path, "wb") as dest:
                        encrypt_backup_stream(plain, encryption_key, dest)
                else:
                    with open(backup_path, "wb") as dest:
                        while True:
                            chunk = plain.read(_BACKUP_STREAM_CHUNK)
                            if not chunk:
                                break
                            dest.write(chunk)
            meta.size_bytes = backup_path.stat().st_size

            # Compute checksum from the written file
            meta.checksum = self._compute_checksum(backup_path)
            meta.status = BackupStatus.COMPLETED
            # 注册表是内存态：先写 sidecar，再跑留存（留存删旧备份时连
            # sidecar 一起删，重启扫描才不会认回已删的备份）。
            self._write_sidecar(meta)
            self._write_manifest_sidecar(
                backup_id, backup_type, parent_backup_id, timestamp,
                manifest_files,
            )

            # Apply retention policy
            self._apply_retention_policy()

            # FULLMARKS Phase 4：备份完成是关键事件，必须有结构化事件。
            try:
                from ..logging_config import log_event

                log_event(
                    logger, "backup.completed",
                    f"备份完成：{backup_id}（{backup_type.value}，"
                    f"{meta.size_bytes} 字节）",
                    backup_id=backup_id,
                    backup_type=str(backup_type.value),
                    size_bytes=int(meta.size_bytes or 0),
                    compressed=bool(compress),
                    encrypted=judged_flag(self.encryption_enabled),
                )
            except Exception:  # noqa: BLE001 - 事件失败不掩盖备份成功
                pass

            return meta

        except Exception as exc:
            meta.status = BackupStatus.FAILED
            meta.metadata["error"] = str(exc)
            # FULLMARKS Phase 4：备份失败是关键事件，必须有结构化事件。
            try:
                from ..logging_config import log_event

                log_event(
                    logger, "backup.failed",
                    f"备份失败：{backup_id}（{backup_type.value}）：{exc}",
                    level=logging.ERROR,
                    backup_id=backup_id,
                    backup_type=str(backup_type.value),
                    error=str(exc),
                )
            except Exception:  # noqa: BLE001 - 事件失败不掩盖原错
                pass
            # 磁盘压力优雅降级（FULLMARKS Phase 2）：写盘中途磁盘满时，
            # 半成品归档留在盘上等于继续占配额——删掉它，并把监视器置
            # 降级（后续非关键写盘暂停）；错误本身原样重抛，显性失败，
            # 绝不静默吞掉。
            try:
                from ..common.disk_pressure import (
                    is_disk_full_error,
                    note_disk_full_error,
                )

                if is_disk_full_error(exc):
                    try:
                        backup_path.unlink(missing_ok=True)
                    except OSError:
                        logger.warning(
                            "磁盘满后清理半成品归档失败：%s", backup_path,
                            exc_info=True,
                        )
                    note_disk_full_error(exc)
            except Exception:  # noqa: BLE001 - 清理/标记失败不掩盖原错
                logger.warning(
                    "备份失败后的磁盘满清理失败（原错仍重抛）",
                    exc_info=True,
                )
            raise

    def _collect_source_data(
        self,
        source: BackupSource,
        source_path: Path,
    ) -> Dict[str, Any]:
        """Collect data from a backup source.

        Files are captured as bytes (base64 in the JSON envelope). SQLite
        databases are captured through ``VACUUM INTO`` so the archive always
        holds one consistent snapshot instead of a main file plus a WAL that
        may or may not belong to it.
        """
        if source_path.is_file():
            file_info = self._read_source_file(source_path)
            return {
                "exists": True,
                "type": "file",
                "path": str(source_path),
                **file_info,
            }
        elif source_path.is_dir():
            files: Dict[str, Any] = {}
            total_size = 0
            for fpath in sorted(source_path.rglob("*")):
                if not fpath.is_file():
                    continue
                # Sidecars of a SQLite DB are captured as part of the
                # VACUUM INTO snapshot of the main file, not separately:
                # archiving a -wal byte-for-byte would let a later restore
                # replay it against a different main file and corrupt it.
                if _is_sqlite_sidecar(fpath):
                    continue
                rel = fpath.relative_to(source_path).as_posix()
                # 顶层排除（例如自动备份时的 backups/ 与 backup.key）：
                # 备份套备份会越备越大，密钥文件随包带走等于把钥匙放进保险箱。
                if rel.split("/")[0] in self.exclude_names:
                    continue
                # 模型 Key 材料永不入包（2026-11-15 起的规矩「备份不带 Key，
                # 换电脑重新填」）：直接跳过并计数，不进
                # ``extract_machine_bound_material``。
                if fpath.name in _NEVER_ARCHIVE_BASENAMES or \
                        ".bak-identity-backfill-" in fpath.name:
                    self._excluded_key_files += 1
                    continue
                file_info = self._read_source_file(fpath)
                files[rel] = file_info
                total_size += file_info["size_bytes"]
            return {
                "exists": True,
                "type": "directory",
                "path": str(source_path),
                "files": files,
                "file_count": len(files),
                "size_bytes": total_size,
            }
        else:
            return {
                "exists": False,
                "type": "unknown",
                "path": str(source_path),
                "size_bytes": 0,
            }

    def _read_source_file(self, path: Path) -> Dict[str, Any]:
        """Read one file byte-accurately (SQLite via VACUUM INTO).

        含机器绑定密钥的文件（``integrity.key``、``app.env`` 里的密钥变量）先经
        ``extract_machine_bound_material`` 还原成原始材料再入包，并打
        ``machine_bound`` 标记；恢复时按标记用目标机的 DPAPI 重包。没有标记的
        文件原样入包。模型 Key 文件（``model_config.key``、
        ``model_registry.sqlite3``）走查时已跳过，永远到不了这里。
        本机解不开密钥时 ``extract_*`` 抛中文 ``ValueError``，整个备份
        失败、不写归档 —— 写一个恢复不了的包比不备份更糟。
        """
        is_sqlite = _is_sqlite_file(path)
        raw = (_read_sqlite_snapshot(path) if is_sqlite
               else read_bounded_bytes(path, MAX_ARCHIVE_BYTES))
        content, marker = extract_machine_bound_material(path.name, raw)
        entry: Dict[str, Any] = {
            "encoding": "base64",
            "content_b64": base64.b64encode(content).decode("ascii"),
            "size_bytes": len(content),
            "modified": path.stat().st_mtime,
            "sqlite": is_sqlite,
            "sha256": hashlib.sha256(content).hexdigest(),
        }
        if marker is not None:
            entry["machine_bound"] = marker
        return entry

    # ------------------------------------------------------------------
    # 增量 / 流式写归档（FULLMARKS 泄漏修复）
    # ------------------------------------------------------------------

    def _resolve_incremental_parent(
        self,
        backup_type: BackupType,
        parent_backup_id: Optional[str],
    ) -> Optional[BackupMetadata]:
        """增量/差异的父备份：显式指定优先，否则取最近已完成备份。

        INCREMENTAL 取最近一次已完成备份（不限类型——其清单即截至当时的
        全量文件态）；DIFFERENTIAL 取最近一次已完成 FULL 备份。
        """
        if parent_backup_id:
            meta = self.get_backup(parent_backup_id)
            if meta is not None and meta.status in (
                BackupStatus.COMPLETED,
                BackupStatus.VERIFIED,
            ):
                return meta
            logger.warning(
                "增量备份指定的父备份 %s 不可用", parent_backup_id
            )
            return None
        if backup_type == BackupType.DIFFERENTIAL:
            return self.latest_backup(backup_type=BackupType.FULL)
        return self.latest_backup()

    def _read_manifest_sidecar(
        self, backup_id: str
    ) -> Optional[Dict[str, Any]]:
        """读父备份的每文件清单；缺失/损坏返回 None（调用方回落全量）。"""
        path = self.backup_dir / f"{backup_id}.manifest.json"
        try:
            raw = load_json_file(path)
        except (OSError, ValueError):
            return None
        if not isinstance(raw, dict) or raw.get("backup_id") != backup_id:
            return None
        return raw

    def _write_manifest_sidecar(
        self,
        backup_id: str,
        backup_type: BackupType,
        parent_backup_id: Optional[str],
        timestamp: float,
        files: Dict[str, Dict[str, Any]],
    ) -> None:
        """写每文件清单 sidecar（小 JSON）：下一次增量靠它判断文件是否变过。

        ``files`` 的键是 ``"<source>:<rel>"``，值含 ``mtime_ns`` /
        ``size`` / ``sha256``（未入包文件 sha256 沿用父清单值或 None）/
        ``included``。清单记录本次看到的全部文件（不论是否入包），
        因此增量链的父清单永远是截至父备份时的全量文件态。
        """
        sidecar = self.backup_dir / f"{backup_id}.manifest.json"
        atomic_write_text(
            sidecar,
            json.dumps(
                {
                    "backup_id": backup_id,
                    "timestamp": timestamp,
                    "backup_type": backup_type.value,
                    "parent_backup_id": parent_backup_id,
                    "files": files,
                },
                ensure_ascii=False,
            ),
        )

    # ------------------------------------------------------------------
    # 备份排除钩子（FULLMARKS 流式重写补漏）
    #
    # 流式写（``_write_source_stream``）绕过了旧路 ``_collect_source_data``，
    # 子类的净化覆写因此成了死代码，凭据与运行痕迹原样入包。排除判定必须
    # 挂在流式走查上：基类默认全部入包（除 ``_NEVER_ARCHIVE_BASENAMES``
    # 与顶层 ``exclude_names`` 之外），子类按需覆写。
    # ------------------------------------------------------------------

    def _backup_file_excluded(
        self, source: "BackupSource", rel: str, fpath: "Path"
    ) -> Optional[str]:
        """该文件是否不入包。返回 ``'runtime'`` / ``'protected'``，None 表示入包。

        ``rel`` 是 source 内的相对路径（单文件 source 用文件名）。
        """
        return None

    def _note_backup_excluded(
        self, reason: str, source: "BackupSource", rel: str, fpath: "Path"
    ) -> None:
        """排除记账（回执计数）：基类为空操作，子类按 reason 计数。"""
        return None

    def _note_backup_included(
        self, source: "BackupSource", rel: str, size: int
    ) -> None:
        """入包记账（例如工作区附件计数）：基类为空操作。"""
        return None

    def _write_backup_envelope_stream(
        self,
        out: Any,
        backup_id: str,
        backup_type: BackupType,
        sources: List[BackupSource],
        timestamp: float,
        description: str,
        parent_backup_id: Optional[str],
        parent_manifest: Optional[Dict[str, Any]],
        manifest_files: Dict[str, Dict[str, Any]],
    ) -> None:
        """流式写归档 JSON 信封：逐段写，不建整份 dict。"""
        def js(v):
            return json.dumps(v, ensure_ascii=False, default=str)

        def w(s):
            out.write(s if isinstance(s, bytes) else s.encode("utf-8"))
        w('{"backup_id": ')
        w(js(backup_id))
        w(', "backup_type": ')
        w(js(backup_type.value))
        w(', "sources": ')
        w(js([s.value for s in sources]))
        w(', "timestamp": ')
        w(js(timestamp))
        w(', "description": ')
        w(js(description))
        w(', "parent_backup_id": ')
        w(js(parent_backup_id))
        w(', "data": {')
        first = True
        for source in sources:
            if not first:
                w(", ")
            first = False
            w(js(source.value))
            w(": ")
            source_path = self.source_paths.get(source)
            if source_path is None or not source_path.exists():
                w('{"exists": false, "content": null}')
                continue
            self._write_source_stream(
                out, source, source_path, parent_manifest, manifest_files
            )
        w("}}")

    def _write_source_stream(
        self,
        out: Any,
        source: BackupSource,
        source_path: Path,
        parent_manifest: Optional[Dict[str, Any]],
        manifest_files: Dict[str, Dict[str, Any]],
    ) -> None:
        """流式写一个 source 的记录（与旧 _collect_source_data 同结构）。"""
        def js(v):
            return json.dumps(v, ensure_ascii=False, default=str)

        def w(s):
            out.write(s if isinstance(s, bytes) else s.encode("utf-8"))
        if source_path.is_file():
            reason = self._backup_file_excluded(
                source, source_path.name, source_path
            )
            if reason is not None:
                # 受保护的单文件 source（旧 _collect_source_data 的
                # skipped_protected 形态）：不入包、不记 from_parent。
                self._note_backup_excluded(
                    reason, source, source_path.name, source_path
                )
                w('{"exists": false, "type": "skipped_protected", "path": ')
                w(js(str(source_path)))
                w(', "size_bytes": 0}')
                return
            w('{"exists": true, "type": "file", "path": ')
            w(js(str(source_path)))
            w(", ")
            if self._manifest_unchanged(
                source, source_path, source_path.name,
                parent_manifest, manifest_files,
            ):
                # 单文件 source 且文件未变：写一个无内容的占位，恢复时该
                # 文件来自父备份（父备份已先恢复，占位不覆盖）。
                w('"encoding": "base64", "content_b64": null'
                  f', "size_bytes": {source_path.stat().st_size}'
                  f', "modified": {source_path.stat().st_mtime}'
                  f', "sqlite": {str(_is_sqlite_file(source_path)).lower()}'
                  ', "from_parent": true')
            else:
                self._write_file_entry_stream(
                    out, source, source_path, source_path.name,
                    parent_manifest, manifest_files, entry_key_only=True,
                    bare=True,
                )
            w("}")
            return
        if source_path.is_dir():
            w('{"exists": true, "type": "directory", "path": ')
            w(js(str(source_path)))
            w(', "files": {')
            total_size = 0
            count = 0
            first = True
            seen: set = set()
            for fpath in sorted(source_path.rglob("*")):
                if not fpath.is_file():
                    continue
                if _is_sqlite_sidecar(fpath):
                    continue
                rel = fpath.relative_to(source_path).as_posix()
                if rel.split("/")[0] in self.exclude_names:
                    continue
                if fpath.name in _NEVER_ARCHIVE_BASENAMES or \
                        ".bak-identity-backfill-" in fpath.name:
                    self._excluded_key_files += 1
                    continue
                # 子类净化钩子（运行时痕迹 / 明文凭据）：旧路
                # _collect_source_data 的覆写在流式路径上是死代码，判定
                # 必须挂在这里。被排除的仍记 seen（不算删除）与清单条目
                # （excluded: True），避免明文全量→加密增量时漏含该文件。
                reason = self._backup_file_excluded(source, rel, fpath)
                if reason is not None:
                    self._note_backup_excluded(reason, source, rel, fpath)
                    seen.add(rel)
                    stat = fpath.stat()
                    manifest_files[f"{source.value}:{rel}"] = {
                        "mtime_ns": stat.st_mtime_ns,
                        "size": stat.st_size,
                        "sha256": None,
                        "included": False,
                        "excluded": True,
                    }
                    continue
                seen.add(rel)
                # 未变文件不进归档（只记清单），files 字典里只剩入包文件。
                if self._manifest_unchanged(
                    source, fpath, rel, parent_manifest, manifest_files
                ):
                    continue
                if not first:
                    w(", ")
                first = False
                w(js(rel))
                w(": ")
                included, size = self._write_file_entry_stream(
                    out, source, fpath, rel,
                    parent_manifest, manifest_files,
                )
                if included:
                    total_size += size
                    count += 1
                    self._note_backup_included(source, rel, size)
            # 父清单里有、磁盘上没了的文件：记删除条目，恢复时删目标文件。
            if parent_manifest is not None:
                prefix = f"{source.value}:"
                parent_files = parent_manifest.get("files") or {}
                for key in sorted(parent_files):
                    if not key.startswith(prefix):
                        continue
                    rel = key[len(prefix):]
                    if rel in seen:
                        continue
                    if not first:
                        w(", ")
                    first = False
                    w(js(rel))
                    w(": ")
                    w('{"deleted": true}')
            w('}, "file_count": ')
            w(str(count))
            w(', "size_bytes": ')
            w(str(total_size))
            w("}")
            return
        w('{"exists": false, "type": "unknown", "path": ')
        w(js(str(source_path)))
        w(', "size_bytes": 0}')

    def _manifest_unchanged(
        self,
        source: BackupSource,
        fpath: Path,
        rel: str,
        parent_manifest: Optional[Dict[str, Any]],
        manifest_files: Dict[str, Dict[str, Any]],
    ) -> bool:
        """增量判定：父清单里同键文件 (mtime_ns, size) 都相同即未变。

        未变时只在清单里记 ``included: false``（sha256 沿用父值），
        调用方不把该文件写进归档。返回 True 表示未变。
        """
        if parent_manifest is None:
            return False
        stat = fpath.stat()
        key = f"{source.value}:{rel}"
        parent_entry = (parent_manifest.get("files") or {}).get(key)
        if parent_entry is None:
            return False
        # 父清单里该文件是被排除的（excluded: True）：它从未入包，不能
        # 当「未变」跳过——否则明文全量→加密增量时该文件永远漏含。
        if parent_entry.get("excluded"):
            return False
        if (
            parent_entry.get("mtime_ns") == stat.st_mtime_ns
            and parent_entry.get("size") == stat.st_size
        ):
            manifest_files[key] = {
                "mtime_ns": stat.st_mtime_ns,
                "size": stat.st_size,
                "sha256": parent_entry.get("sha256"),
                "included": False,
            }
            return True
        return False

    def _write_file_entry_stream(
        self,
        out: Any,
        source: BackupSource,
        fpath: Path,
        rel: str,
        parent_manifest: Optional[Dict[str, Any]],
        manifest_files: Dict[str, Dict[str, Any]],
        entry_key_only: bool = False,
        bare: bool = False,
    ) -> Tuple[bool, int]:
        """流式写出一个已判定入包的文件条目。

        内容分块 base64 流写，边写边算 sha256；SQLite 仍先 VACUUM INTO
        快照再流写；机器绑定材料只看文件名（integrity.key / app.env 等
        小文件）才整读解包，其余文件绝不整读。返回 ``(是否入包, 入包字节数)``。
        未变文件由调用方先经 :meth:`_manifest_unchanged` 拦下，不到这里。
        """
        def js(v):
            return json.dumps(v, ensure_ascii=False, default=str)

        def w(s):
            out.write(s if isinstance(s, bytes) else s.encode("utf-8"))
        key = f"{source.value}:{rel}"
        stat = fpath.stat()
        mtime_ns = stat.st_mtime_ns
        is_sqlite = _is_sqlite_file(fpath)
        gated = (
            _dpapi_purpose_for(fpath.name) is not None
            or fpath.name == "app.env"
        )
        snap_tmp = None
        try:
            if is_sqlite:
                snap_tmp = tempfile.TemporaryDirectory(
                    prefix="jarvis_backup_snapshot_"
                )
                snap_path = Path(snap_tmp.name) / "snapshot.db"
                vacuum_into(str(fpath), str(snap_path), allow_writer_fallback=True)
                data_path = snap_path
            else:
                data_path = fpath
            content_override: Optional[bytes] = None
            marker: Optional[Dict[str, Any]] = None
            if gated:
                raw = read_bounded_bytes(data_path, 16 * 1024 * 1024)
                content_override, marker = extract_machine_bound_material(
                    fpath.name, raw
                )
            size = (
                len(content_override)
                if content_override is not None
                else data_path.stat().st_size
            )
            if not bare:
                w("{")
            w('"encoding": "base64", "content_b64": "')
            digest = hashlib.sha256()
            if content_override is not None:
                digest.update(content_override)
                out.write(base64.b64encode(content_override))
            else:
                leftover = bytearray()
                with open(data_path, "rb") as fh:
                    while True:
                        chunk = fh.read(_BACKUP_STREAM_CHUNK)
                        if not chunk:
                            break
                        digest.update(chunk)
                        leftover += chunk
                        aligned = len(leftover) // 3 * 3
                        if aligned:
                            out.write(
                                base64.b64encode(bytes(leftover[:aligned]))
                            )
                            del leftover[:aligned]
                if leftover:
                    out.write(base64.b64encode(bytes(leftover)))
            w('", "size_bytes": ')
            w(str(size))
            w(', "modified": ')
            w(js(stat.st_mtime))
            w(', "sqlite": ')
            w("true" if is_sqlite else "false")
            w(', "sha256": ')
            w(js(digest.hexdigest()))
            if marker is not None:
                w(', "machine_bound": ')
                w(js(marker))
            if not bare:
                w("}")
        finally:
            if snap_tmp is not None:
                snap_tmp.cleanup()
        manifest_files[key] = {
            "mtime_ns": mtime_ns,
            "size": stat.st_size,
            "sha256": digest.hexdigest(),
            "included": True,
        }
        return True, size

    def _compute_checksum(self, filepath: Path) -> str:
        """Compute SHA-256 checksum of a file."""
        sha256 = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    # ------------------------------------------------------------------
    # Backup listing & lookup
    # ------------------------------------------------------------------

    def list_backups(
        self,
        backup_type: Optional[BackupType] = None,
        status: Optional[BackupStatus] = None,
        limit: Optional[int] = None,
    ) -> List[BackupMetadata]:
        """List backups, optionally filtered.

        Args:
            backup_type: Optional filter by backup type.
            status: Optional filter by status.
            limit: Maximum number of results (newest first).

        Returns:
            List of ``BackupMetadata`` objects, newest first.
        """
        judged_type = (judged_enum(backup_type, BackupType)
                       if backup_type is not None else None)
        judged_status = (judged_enum(status, BackupStatus)
                         if status is not None else None)
        if (backup_type is not None and judged_type is None) or (
                status is not None and judged_status is None):
            raise ValueError("invalid backup list filter")
        results = [b for b in self.backups.values()
                   if isinstance(b, BackupMetadata)]
        if judged_type is not None:
            results = [b for b in results if b.backup_type == judged_type]
        if judged_status is not None:
            results = [b for b in results if b.status == judged_status]
        results.sort(
            key=lambda b: judged_timestamp(b.timestamp) or 0.0, reverse=True)

        if limit is not None:
            results = results[:clamp_limit(limit, max_limit=10000)]

        return results

    def get_backup(self, backup_id: str) -> Optional[BackupMetadata]:
        """Get a backup by ID（垃圾 id 读 None 不崩）。"""
        judged = judged_backup_id(backup_id)
        return self.backups.get(judged) if judged is not None else None

    def latest_backup(
        self,
        backup_type: Optional[BackupType] = None,
    ) -> Optional[BackupMetadata]:
        """Get the most recent (successful) backup."""
        backups = self.list_backups(
            backup_type=backup_type,
            status=BackupStatus.COMPLETED,
            limit=1,
        )
        return backups[0] if backups else None

    # ------------------------------------------------------------------
    # Verification
    # ------------------------------------------------------------------

    def verify_backup(self, backup_id: str) -> bool:
        """Verify the integrity of a backup.

        Checks that:
        - The backup file exists
        - The stored checksum matches the actual file checksum
        - The file can be decompressed/decoded

        Args:
            backup_id: ID of the backup to verify.

        Returns:
            True if verification passes, False otherwise.
        """
        meta = self.get_backup(backup_id)
        if meta is None or not isinstance(meta.file_path, str):
            return False

        filepath = Path(meta.file_path)
        if not filepath.exists():
            return False

        # Check checksum
        actual_checksum = self._compute_checksum(filepath)
        if actual_checksum != meta.checksum:
            return False

        # Try to read/decompress (decrypt first when the archive is encrypted).
        try:
            if filepath.stat().st_size > MAX_ARCHIVE_BYTES:
                return False
            raw = read_bounded_bytes(filepath, MAX_ARCHIVE_BYTES)
            raw = self._decrypt_blob(raw, meta)
            if meta.compressed:
                bounded_gzip_decompress(raw)
            else:
                json.loads(raw.decode("utf-8"))
        except Exception:
            return False

        meta.status = BackupStatus.VERIFIED
        return True

    # ------------------------------------------------------------------
    # Restore
    # ------------------------------------------------------------------

    def restore_backup(
        self,
        backup_id: str,
        sources: Optional[List[BackupSource]] = None,
        target_dir: Optional[Path] = None,
        _chain: frozenset = frozenset(),
    ) -> RestoreResult:
        """Restore from a backup.

        Args:
            backup_id: ID of the backup to restore from.
            sources: Specific sources to restore (None = all).
            target_dir: Optional alternate target directory (None = original).

        Returns:
            A ``RestoreResult`` describing the outcome.
        """
        start_time = time.time()
        judged_id = judged_backup_id(backup_id)
        if sources is not None and judged_sources(sources, BackupSource) is None:
            return RestoreResult(
                success=False, backup_id=judged_id or "",
                error_message="invalid restore sources",
                status=RestoreStatus.FAILED)
        if target_dir is not None and judged_optional_path_text(
                target_dir) in (False, None):
            return RestoreResult(
                success=False, backup_id=judged_id or "",
                error_message="invalid restore target",
                status=RestoreStatus.FAILED)
        meta = self.get_backup(backup_id)

        if meta is None:
            return RestoreResult(
                success=False,
                backup_id=judged_id or "",
                error_message=f"Backup '{judged_id or ''}' not found",
                status=RestoreStatus.FAILED,
            )
        # 存量/篡改 meta 行用时复判定（restore-check-c）：容器
        # file_path 绝不崩、裸串 sources 绝不逐字拆、compressed
        # 只有真 True 才解压、父链环/过深绝不递归崩。
        backup_id = judged_backup_id(meta.backup_id)
        meta_sources = judged_sources(meta.sources, BackupSource)
        meta_type = judged_enum(meta.backup_type, BackupType)
        meta_parent = judged_optional_id(meta.parent_backup_id)
        meta_path = judged_optional_path_text(meta.file_path)
        if (backup_id is None or meta_sources is None or meta_type is None
                or meta_parent is False or meta_path is False
                or backup_id in _chain or len(_chain) >= 64):
            return RestoreResult(
                success=False, backup_id=judged_id or "",
                error_message="invalid backup metadata shape",
                status=RestoreStatus.FAILED)
        if meta_path is None:
            return RestoreResult(
                success=False,
                backup_id=backup_id,
                error_message="Backup file path not set",
                status=RestoreStatus.FAILED,
            )

        filepath = Path(meta_path)
        if not filepath.is_file():
            return RestoreResult(
                success=False,
                backup_id=backup_id,
                error_message="Backup file not found",
                status=RestoreStatus.FAILED,
            )

        # 增量/差异恢复：先恢复父备份链（递归），再恢复本包；父备份不
        # 在本机时拒绝——否则恢复出的只是增量部分的残缺态。
        parent_files = 0
        parent_bytes = 0
        if meta_type in (
            BackupType.INCREMENTAL,
            BackupType.DIFFERENTIAL,
        ) and meta_parent:
            parent_result = self.restore_backup(
                meta_parent, sources=sources, target_dir=target_dir,
                _chain=_chain | {backup_id},
            )
            if not parent_result.success:
                return RestoreResult(
                    success=False,
                    backup_id=backup_id,
                    error_message=(
                        f"父备份 {meta_parent} 恢复失败："
                        f"{parent_result.error_message}"
                    ),
                    status=RestoreStatus.FAILED,
                )
            parent_files = parent_result.total_files_restored
            parent_bytes = parent_result.total_bytes_restored

        try:
            # Read (bounded), decrypt (when encrypted), decompress
            # (bounded), then judged archive parse: garbage shapes
            # refuse the whole archive before writing anything.
            from src.common.restore_value import parse_archive_json

            if filepath.stat().st_size > MAX_ARCHIVE_BYTES:
                raise ValueError("backup archive too large")
            raw = read_bounded_bytes(filepath, MAX_ARCHIVE_BYTES)
            try:
                raw = self._decrypt_blob(raw, meta)
            except UnsupportedBackupVersionError as exc:
                # 坏版本原样透传，绝不改写成错钥口径；此时尚未写
                # 任何文件，目标保持原样（演练哨兵行数/哈希不变）。
                return RestoreResult(
                    success=False,
                    backup_id=backup_id,
                    error_message=str(exc),
                    duration_seconds=time.time() - start_time,
                    status=RestoreStatus.FAILED,
                )
            except ValueError:
                return RestoreResult(
                    success=False,
                    backup_id=backup_id,
                    error_message="backup decrypt failed: encryption_key missing or wrong; provide the correct encryption_key to restore",
                    duration_seconds=time.time() - start_time,
                    status=RestoreStatus.FAILED,
                )
            if judged_flag(meta.compressed):
                raw = bounded_gzip_decompress(raw)

            backup_data = parse_archive_json(raw)
            if backup_data is None:
                return RestoreResult(
                    success=False,
                    backup_id=backup_id,
                    error_message="invalid backup archive shape",
                    duration_seconds=time.time() - start_time,
                    status=RestoreStatus.FAILED,
                )

            sources_to_restore = sources if sources else meta_sources
            restored_sources: List[BackupSource] = []
            total_files = 0
            total_bytes = 0

            # 先全量预检（路径穿越 + base64/size/sha256），再重包、再写：
            # 坏包在写第一个文件之前就被拒，绝不半恢复。
            for source in sources_to_restore:
                source_data = backup_data.get("data", {}).get(source.value)
                if not (isinstance(source_data, dict) and source_data.get("exists")):
                    continue
                if source_data.get("type") == "file":
                    if not source_data.get("from_parent"):
                        self._validate_file_entry(source_data)
                elif source_data.get("type") == "directory":
                    probe_root = (
                        Path(target_dir) / source.value
                        if target_dir is not None
                        else (self.source_paths.get(source) or Path("."))
                    )
                    for rel_path, file_info in (
                        source_data.get("files") or {}
                    ).items():
                        safe_join(probe_root, str(rel_path))
                        if isinstance(file_info, dict) and not file_info.get(
                            "deleted"
                        ) and not file_info.get("from_parent"):
                            self._validate_file_entry(file_info)
            # 先完成全部密钥重包，再写任何文件：目标机 DPAPI 不可用时在这里
            # 失败，目标目录保持原样（不覆盖已有文件）。
            for source in sources_to_restore:
                source_data = backup_data.get("data", {}).get(source.value)
                if isinstance(source_data, dict) and source_data.get("exists"):
                    self._rewrap_source_entries(source_data)

            for source in sources_to_restore:
                source_val = source.value
                if source_val not in backup_data.get("data", {}):
                    continue

                source_data = backup_data["data"][source_val]
                if not source_data.get("exists"):
                    continue

                # Determine target path
                if target_dir is not None:
                    target = Path(target_dir) / source_val
                else:
                    source_path = self.source_paths.get(source)
                    if source_path is None:
                        continue
                    target = source_path

                target.parent.mkdir(parents=True, exist_ok=True)

                if source_data.get("type") == "file":
                    # from_parent 占位：该文件未变、内容在父备份里，父备份
                    # 已先恢复，这里跳过（占位的 content_b64 为 null）。
                    if source_data.get("from_parent"):
                        restored_sources.append(source)
                        continue
                    restored = self._write_restored_file(
                        target, source_data, source_data.get("sqlite", False)
                    )
                    total_files += 1
                    total_bytes += restored
                elif source_data.get("type") == "directory":
                    files = source_data.get("files", {})
                    for rel_path, file_info in files.items():
                        file_target = safe_join(target, str(rel_path))
                        # 增量删除条目：删目标文件（父备份恢复出的旧版）。
                        if isinstance(file_info, dict) and file_info.get(
                            "deleted"
                        ):
                            if file_target.exists():
                                file_target.unlink()
                            continue
                        if not isinstance(file_info, dict):
                            continue
                        if file_info.get("from_parent"):
                            continue
                        restored = self._write_restored_file(
                            file_target, file_info, file_info.get("sqlite", False)
                        )
                        total_files += 1
                        total_bytes += restored

                restored_sources.append(source)

            return RestoreResult(
                success=True,
                backup_id=backup_id,
                restored_sources=restored_sources,
                total_files_restored=total_files + parent_files,
                total_bytes_restored=total_bytes + parent_bytes,
                duration_seconds=time.time() - start_time,
                status=RestoreStatus.COMPLETED,
            )

        except Exception as exc:
            return RestoreResult(
                success=False,
                backup_id=backup_id,
                error_message=f"restore failed ({type(exc).__name__})",
                duration_seconds=time.time() - start_time,
                status=RestoreStatus.FAILED,
            )

    @classmethod
    def _rewrap_source_entries(cls, source_data: Dict[str, Any]) -> None:
        """把归档里带 ``machine_bound`` 标记的条目重新包成本机形态。

        注意：``_restore_entry_machine_bound`` 返回新条目、不改原地；
        这里必须把返回值写回（文件源写回 ``source_data`` 本身，目录源
        写回 ``files`` 映射），否则重包结果会被丢弃、恢复写出的仍是
        原始材料（明文密钥）。
        """
        if source_data.get("type") == "file":
            name = Path(str(source_data.get("path") or "")).name
            source_data.update(cls._restore_entry_machine_bound(name, source_data))
            return
        files = source_data.get("files") or {}
        for rel, entry in files.items():
            if isinstance(entry, dict):
                files[rel] = cls._restore_entry_machine_bound(
                    Path(str(rel)).name, entry
                )

    @staticmethod
    def _restore_entry_machine_bound(
        basename: str, entry: Dict[str, Any]
    ) -> Dict[str, Any]:
        """返回重新包裹后的条目；没有标记时原样返回。"""
        marker = entry.get("machine_bound")
        if not isinstance(marker, dict) or not marker:
            return entry
        raw = BackupManager._decode_file_entry(entry)
        wrapped = restore_machine_bound_material(basename, raw, marker)
        updated = dict(entry)
        updated.pop("content", None)
        updated["content_b64"] = base64.b64encode(wrapped).decode("ascii")
        updated["size_bytes"] = len(wrapped)
        updated["sha256"] = hashlib.sha256(wrapped).hexdigest()
        return updated

    @staticmethod
    def _decode_file_entry(entry: Dict[str, Any]) -> bytes:
        """Decode one archived file entry without losing any byte.

        Supports the legacy text format (``content``) so archives written
        before this fix still restore; new archives always carry
        ``content_b64``.
        """
        if "content_b64" in entry and entry["content_b64"] is not None:
            try:
                return b64_decode(entry["content_b64"])
            except (ValueError, TypeError) as exc:
                raise ValueError(
                    "backup entry content_b64 is not valid base64; "
                    "archive is corrupted, refusing to restore"
                ) from exc
        if type(entry.get("content")) is str:
            return entry["content"].encode("utf-8")
        raise ValueError(
            "backup entry carries neither content_b64 nor content; refusing "
            "to restore a file whose bytes are unknown"
        )

    @staticmethod
    def _validate_file_entry(entry: Dict[str, Any]) -> bytes:
        """解码并核对 size/sha256（有则必核），返回字节。

        旧归档条目可能没有 sha256：只核 size（若有）；新归档逐文件带
        sha256，篡改/截断在写盘前被发现，而不是写一半才发现。
        """
        raw = BackupManager._decode_file_entry(entry)
        size = entry.get("size_bytes")
        if size is not None and (type(size) is not int or size != len(raw)):
            raise ValueError(
                "backup entry size mismatch; archive is corrupted")
        digest = entry.get("sha256")
        if digest is not None and (
                type(digest) is not str
                or hashlib.sha256(raw).hexdigest() != digest):
            raise ValueError(
                "backup entry sha256 mismatch; archive is corrupted "
                "or tampered, refusing to restore"
            )
        return raw

    @staticmethod
    def _write_restored_file(
        target: Path,
        entry: Dict[str, Any],
        is_sqlite: bool,
    ) -> int:
        """Write restored bytes atomically and return the byte count.

        The sole authority ``atomic_write_bytes`` means a restore interrupted
        halfway leaves the old file intact rather than a truncated one (and
        its unpredictable temp name cannot be pre-planted as a symlink). For
        SQLite, stale sidecars are removed *after* the main file is in place:
        a leftover ``-wal`` from the pre-restore DB would be replayed against
        the restored file and corrupt it, which is exactly the failure a
        backup is supposed to undo.
        """
        raw = BackupManager._validate_file_entry(entry)
        atomic_write_bytes(target, raw)
        if is_sqlite:
            for suffix in _SQLITE_SIDECAR_SUFFIXES:
                sidecar = target.with_name(target.name + suffix)
                if sidecar.exists():
                    sidecar.unlink(missing_ok=True)
        return len(raw)

    # ------------------------------------------------------------------
    # Retention policy
    # ------------------------------------------------------------------

    def _apply_retention_policy(self) -> int:
        """Apply the retention policy, deleting old backups.

        Returns:
            Number of backups deleted.

        留存判定唯一权威在 TS 核心（双引擎第八十七批 A）：
        completed/verified 过滤、按时间戳排序、条数/天数
        双上限、保最新全量真移植
        ``sidecar/src/backup-retention.ts``（IPC
        ``backup.retention``，validator 判定形 after
        Paperclip MIT @76e93e69
        packages/shared/src/validators/*，上游未检出未
        复制，enterprise/ee 未碰），Python 旧判定全删，
        本方法只做适配：注册表/元数据/文件/删除留
        Python 单真相，只传 typed facts——状态/类型/
        策略枚举串、时间戳与上限数值事实、保全量布尔，
        backup_id/路径/checksum/描述不进 IPC，判定回
        原始序号本地回填 id 删除。核心不可用抛错
        fail-closed：一份备份都不删。global_legacy
        信封（进程全局判定）。
        """
        from src.dual_engine import backup_retention as contract

        policy = self.retention_policy
        backups = list(self.backups.values())
        timestamps = contract.timestamp_facts(
            [b.timestamp for b in backups])
        verdict = contract.default_client().call(
            "apply",
            contract.GLOBAL_SPACE,
            {
                "entries": [
                    {
                        "status": contract.enum_fact(b.status),
                        "backup_type": contract.enum_fact(b.backup_type),
                        "timestamp": timestamp,
                    }
                    for b, timestamp in zip(backups, timestamps, strict=True)
                ],
                "policy_type": contract.enum_fact(policy.policy_type),
                "max_backups": contract.numeric_fact(policy.max_backups),
                "max_age_days": contract.numeric_fact(policy.max_age_days),
                "always_keep_full": judged_flag(policy.always_keep_full),
                "now": contract.numeric_fact(time.time()),
            },
        )
        from src.common.backup_value import (
            backup_retention_verdict_or_none)

        indices = backup_retention_verdict_or_none(
            verdict, len(backups))
        if indices is None:
            raise contract.BackupRetentionContractError(
                "backup retention core refused: "
                "malformed verdict")
        deleted = 0
        for index in indices:
            self._delete_backup(backups[index].backup_id)
            deleted += 1
        return deleted

    def _delete_backup(self, backup_id: str) -> bool:
        """Delete a backup and its file.  Returns False if not found."""
        meta = self.get_backup(backup_id)
        if meta is None:
            return False
        backup_id = meta.backup_id

        if isinstance(meta.file_path, str) and meta.file_path:
            filepath = Path(meta.file_path)
            if filepath.exists():
                filepath.unlink()
        # sidecar 与归档同生共死，否则重启扫描会认回一个已删的备份。
        sidecar = self.backup_dir / f"{backup_id}.meta.json"
        if sidecar.exists():
            sidecar.unlink()
        # 增量清单 sidecar 同理：父备份删了，它的清单不能留给后人当父。
        manifest = self.backup_dir / f"{backup_id}.manifest.json"
        if manifest.exists():
            manifest.unlink()

        del self.backups[backup_id]
        return True

    def prune_old_backups(self) -> int:
        """Manually trigger retention policy application.

        Returns:
            Number of backups deleted.
        """
        return self._apply_retention_policy()

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> BackupStatistics:
        """Compute aggregate backup statistics.

        Returns:
            A ``BackupStatistics`` object with summary data.
        """
        stats = BackupStatistics(total_backups=len(self.backups))

        completed_times: List[float] = []

        for meta in self.backups.values():
            if not isinstance(meta, BackupMetadata):
                continue
            stats.total_size_bytes += judged_size(meta.size_bytes) or 0

            if meta.backup_type == BackupType.FULL:
                stats.full_backups += 1
            elif meta.backup_type == BackupType.INCREMENTAL:
                stats.incremental_backups += 1
            elif meta.backup_type == BackupType.DIFFERENTIAL:
                stats.differential_backups += 1

            if meta.status in (BackupStatus.COMPLETED, BackupStatus.VERIFIED):
                stats.successful_backups += 1
                judged_ts = judged_timestamp(meta.timestamp)
                if judged_ts is not None:
                    completed_times.append(judged_ts)
            elif meta.status == BackupStatus.FAILED:
                stats.failed_backups += 1

        if completed_times:
            stats.oldest_backup_timestamp = min(completed_times)
            stats.newest_backup_timestamp = max(completed_times)

        return stats

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    def generate_report(self) -> Dict[str, Any]:
        """Generate a comprehensive backup report.

        Returns:
            Dictionary with backup statistics and recent backup info.
        """
        stats = self.get_statistics()
        recent = self.list_backups(limit=5)

        return {
            "statistics": stats.to_dict(),
            "retention_policy": {
                "type": (judged_enum(self.retention_policy.policy_type,
                                     RetentionPolicyType)
                         or RetentionPolicyType.BOTH).value,
                "max_backups": judged_count(
                    self.retention_policy.max_backups) or 0,
                "max_age_days": judged_count(
                    self.retention_policy.max_age_days) or 0,
                "always_keep_full": judged_flag(
                    self.retention_policy.always_keep_full),
            },
            "compression_level": judged_count(self.compression_level) or 0,
            "encryption_enabled": judged_flag(self.encryption_enabled),
            "backup_dir": str(self.backup_dir),
            "recent_backups": [b.to_dict() for b in recent],
            "sources_configured": [s.value for s in self.source_paths.keys() if isinstance(s, BackupSource)],
        }
