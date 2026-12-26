"""审计链校验密钥（HMAC-SHA256）—— 让“整链重算”不再能伪造。

为什么需要它
------------
旧链是 ``SHA-256(canonical_json) + prev_hash``：能发现“只改一行”，但拿到库
写权限的人可以把所有 ``event_hash`` / ``link_hash`` 连同 ``chain_state`` 一起
重算，验证依然全绿。这是无密钥哈希链的固有限制，不是实现缺陷。

本模块给链加一把**本机密钥**：

* 生产（``APP_ENV=production``）默认开启；开发/测试默认关闭，保持旧库可读；
* 密钥 32 字节，首次使用时用 ``os.urandom`` 生成；
* 落盘优先 DPAPI（CurrentUser）加密，再叠加“仅当前用户”的 ACL；
* 只提供状态/是否可用，**任何日志都不输出密钥本身**；
* 备份/诊断包/账号导出都不包含密钥文件（见 ``upgrade/backups.py`` 的保护名单）。

恢复策略（明确降级，不静默全红/全绿）
--------------------------------------
密钥**不随备份外传**。如果审计库来自另一台机器 / 另一个 Windows 用户，本机
没有对应密钥：

* 追加仍可用（会记录为无密钥事件；状态/校验接口会明确报告缺密钥）；
* 校验会返回 ``degraded``：``缺少校验密钥，完整性只能做结构检查``，
  结构（序号连续、prev 链接、尾锚点）能查，密码学内容校验明确标记为不可用。

环境变量
--------
``JARVIS_AUDIT_CHAIN_KEY``
    直接给密钥（hex / base64 / 32 字节原文）。用于容器与测试，避免落盘。
``JARVIS_AUDIT_CHAIN_KEY_FILE``
    覆盖密钥文件路径；缺省取审计库同目录的 ``audit_chain.key``。
``JARVIS_AUDIT_CHAIN_KEY_MODE``
    ``auto``（默认，生产开）/ ``on`` / ``off``。
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import logging
import os
import threading
from pathlib import Path
from typing import Optional

from src.common.hash_chain import DEFAULT_HASH_ALG, HASH_ALGORITHMS
from src.common.base64_codec import b64_decode

logger = logging.getLogger("jarvis.kernel.audit.chain_key")

HMAC_ALG = "hmac-sha256"
KEY_BYTES = 32
_KEY_ENV = "JARVIS_AUDIT_CHAIN_KEY"
_KEY_FILE_ENV = "JARVIS_AUDIT_CHAIN_KEY_FILE"
_MODE_ENV = "JARVIS_AUDIT_CHAIN_KEY_MODE"
_ENV_MARKERS = ("APP_ENV", "JARVIS_ENV", "ENV")

_DPAPI_PREFIX = b"JARVIS-AUDIT-CHAIN-KEY-DPAPI-1\n"
_RAW_PREFIX = b"JARVIS-AUDIT-CHAIN-KEY-RAW-1\n"
# 改名（LIUHAO → JARVIS）前可能落盘的旧头：只读兼容，永不新写。
_LEGACY_DPAPI_PREFIX = b"LIUHAO-AUDIT-CHAIN-KEY-DPAPI-1\n"
_LEGACY_RAW_PREFIX = b"LIUHAO-AUDIT-CHAIN-KEY-RAW-1\n"

_lock = threading.Lock()
_cached_key: Optional[bytes] = None
_cache_loaded = False
# 缓存对应的密钥文件路径。路径变了（AUDIT_DB_PATH / KEY_FILE 被重绑）
# 必须重读，否则旧路径的「缺密钥」负缓存会毒化新路径：后台线程在
# create=False 时把 missing 缓存下来，之后 create=True 也直接返
# None、永不生成（CI shard 2 test_production_defaults_to_keyed_chain
# 实测 sha256 而非 hmac-sha256）。
_cached_path: Optional[Path] = None
# 负缓存是否只是「当时文件不存在」（create=False 探查）。只有这种
# 负缓存允许之后的 create=True 重试生成；写失败的负缓存不重试，
# 避免每次追加都重复尝试写盘+刷警告。
_cached_missing = False
# 负缓存对应的文件 stamp：文件被修复/补回（stamp 变）后必须重读，
# 不能让一次 unreadable/missing 毒化整个进程（cache-sweep
# 2026-12-26）。正缓存不查 stamp：已知钥匙轮换走重启口径不变。
_cached_stamp: Optional[tuple] = None
# 本进程曾经成功读到/生成过密钥的路径。密钥文件在本进程生命周期内
# 消失（被删/盘掉线）后，绝不静默重造一把新钥匙：新钥匙签出的事件
# 与旧钥匙的事件同处一链却永远验不过，且 status 会从 missing 翻回
# available，把「密钥丢失」这个必须暴露的降级状态伪装成已启用。
# 这正是 create=False「不临时造钥匙」原则对 create=True 的延伸——
# 区别只在调用方：某个尚无带密钥历史的库（新装/单例后台追加）走
# create=True 时，它并不知道这把钥匙曾经存在。CI shard 2 实测：
# 后台线程的单例追加在测试删钥匙的窗口内重造了钥匙，缺密钥追加
# 因此签成 hmac-sha256 而非如实降级的 sha256。轮换钥匙的正道是
# 删文件后重启进程（新进程无此记录，照常生成）。
_known_key_paths: set[Path] = set()


# --------------------------------------------------------------------------- #
# 路径 / 模式
# --------------------------------------------------------------------------- #

def _is_production() -> bool:
    for name in _ENV_MARKERS:
        value = (os.environ.get(name) or "").strip().lower()
        if value in ("production", "prod"):
            return True
    return False


def key_mode() -> str:
    """``on`` / ``off``。``auto`` 只看部署环境。"""
    raw = (os.environ.get(_MODE_ENV) or "auto").strip().lower()
    if raw in ("1", "on", "true", "yes", "required"):
        return "on"
    if raw in ("0", "off", "false", "no", "disabled"):
        return "off"
    return "on" if _is_production() else "off"


def key_file_path() -> Path:
    configured = (os.environ.get(_KEY_FILE_ENV) or "").strip()
    if configured:
        return Path(configured)
    db = (os.environ.get("AUDIT_DB_PATH") or "").strip()
    base = Path(db).parent if db else Path(os.environ.get("JARVIS_DATA_DIR", "data"))
    return base / "audit_chain.key"


# --------------------------------------------------------------------------- #
# DPAPI（Windows 当前用户）
# --------------------------------------------------------------------------- #

def _dpapi_protect(data: bytes) -> Optional[bytes]:
    if os.name != "nt":
        return None
    try:
        import win32crypt  # type: ignore

        return win32crypt.CryptProtectData(
            data, "jarvis-audit-chain-key", None, None, None, 0
        )
    except Exception:  # noqa: BLE001 - 无 pywin32 时退回原始字节 + ACL
        return None


def _dpapi_unprotect(blob: bytes) -> Optional[bytes]:
    if os.name != "nt":
        return None
    try:
        import win32crypt  # type: ignore

        _description, data = win32crypt.CryptUnprotectData(
            blob, None, None, None, 0
        )
        return data
    except Exception:  # noqa: BLE001 - 其他机器/用户加密的密钥必须按不可用处理
        return None


# --------------------------------------------------------------------------- #
# 读取 / 生成
# --------------------------------------------------------------------------- #

def _decode_env_key(raw: str) -> Optional[bytes]:
    text = raw.strip()
    if not text:
        return None
    for decoder in (bytes.fromhex, b64_decode):
        try:
            candidate = decoder(text)
        except (ValueError, binascii.Error):
            continue
        if len(candidate) == KEY_BYTES:
            return candidate
    encoded = text.encode("utf-8", "ignore")
    return encoded if len(encoded) == KEY_BYTES else None


def _read_file(path: Path) -> Optional[bytes]:
    try:
        payload = path.read_bytes()
    except OSError:
        return None
    for prefix in (_DPAPI_PREFIX, _LEGACY_DPAPI_PREFIX):
        if payload.startswith(prefix):
            try:
                blob = b64_decode(payload[len(prefix):])
            except (ValueError, binascii.Error):
                return None
            plain = _dpapi_unprotect(blob)
            return plain if plain and len(plain) == KEY_BYTES else None
    for prefix in (_RAW_PREFIX, _LEGACY_RAW_PREFIX):
        if payload.startswith(prefix):
            try:
                raw = b64_decode(payload[len(prefix):])
            except (ValueError, binascii.Error):
                return None
            return raw if len(raw) == KEY_BYTES else None
    # 兼容最早的无头原始 32 字节格式。先按精确长度判断，避免随机密钥
    # 末尾恰好是 0x0A/0x0D 时被下面的 rstrip 误删。
    if len(payload) == KEY_BYTES:
        return payload
    trimmed = payload.rstrip(b"\r\n")
    return trimmed if len(trimmed) == KEY_BYTES else None


def _write_file(path: Path, key: bytes) -> bool:
    """原子写 + DPAPI + ACL；失败返回 False（不抛，避免审计写入被密钥问题拖垮）。"""
    encrypted = _dpapi_protect(key)
    if encrypted:
        payload = _DPAPI_PREFIX + base64.b64encode(encrypted)
    else:
        payload = _RAW_PREFIX + base64.b64encode(key)
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        # Windows 上 os.open 默认是文本模式（会把 \n 改写成 \r\n，并破坏
        # 二进制密文），所以必须显式带 O_BINARY。
        fd = os.open(
            str(tmp),
            os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0),
            0o600,
        )
        try:
            os.write(fd, payload)
        finally:
            os.close(fd)
        os.replace(tmp, path)
    except OSError:
        logger.warning("审计链密钥写入失败：%s（本次退回无密钥追加）", path,
                       exc_info=True)
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return False
    try:
        from src.common.windows_acl import tighten_current_user_only

        if not tighten_current_user_only(path):
            logger.warning("审计链密钥文件 ACL 未能收紧为仅当前用户：%s", path)
    except Exception:  # noqa: BLE001 - ACL 失败不应影响密钥可用性
        logger.warning("审计链密钥 ACL 设置失败：%s", path, exc_info=True)
    return True


def _file_stamp(path: Path) -> Optional[tuple]:
    try:
        stat = path.stat()
    except OSError:
        return None
    return (stat.st_mtime_ns, stat.st_size, stat.st_ino)


def get_key(*, create: bool) -> Optional[bytes]:
    """读取（必要时生成）本机密钥。返回 ``None`` 表示不可用。

    ``create=False`` 用于校验/状态查询：绝不因为“没有密钥”就临时造一把新的，
    那会让旧密钥事件永远无法验证，还会把问题伪装成“已启用”。
    """
    global _cached_key, _cache_loaded, _cached_path, _cached_missing
    global _cached_stamp

    configured = (os.environ.get(_KEY_ENV) or "").strip()
    if configured:
        decoded = _decode_env_key(configured)
        if decoded is None:
            if not _cache_loaded:
                logger.error("审计链密钥环境变量格式无效（必须是 32 字节）")
            return None
        return decoded

    with _lock:
        path = key_file_path()
        if _cache_loaded and _cached_path == path:
            if _cached_key is None and _file_stamp(path) != _cached_stamp:
                pass  # 负缓存后文件已修复/补回/消失：落到下面重读
            elif _cached_key is not None or not create or path.exists() \
                    or not _cached_missing:
                return _cached_key
            # 负缓存（create=False 时文件不存在）不能挡住之后的生成：
            # 文件仍不存在且本次允许 create，就落到下面的生成路径。
            # 文件存在但解不开时上面已 return，绝不造新钥匙覆盖。
        if path.exists():
            key = _read_file(path)
            if key is not None:
                _cached_key, _cache_loaded, _cached_path = key, True, path
                _cached_missing = False
                _cached_stamp = _file_stamp(path)
                _known_key_paths.add(path)
                return key
            # 文件存在但解不开：可能是别的机器/用户加密的，明确不可用。
            _cached_key, _cache_loaded, _cached_path = None, True, path
            _cached_missing = False
            _cached_stamp = _file_stamp(path)
            return None
        if not create:
            _cached_key, _cache_loaded, _cached_path = None, True, path
            _cached_missing = True
            _cached_stamp = _file_stamp(path)
            return None
        if path in _known_key_paths:
            # 本进程见过这把钥匙、文件却不见了：这是丢失，不是首次
            # 启用。绝不重造（见 _known_key_paths 注释）；如实降级
            # 为无密钥追加，status 保持 missing 直到重启/恢复文件。
            logger.warning(
                "审计链密钥文件在本进程运行期间消失：%s"
                "（不重造新钥匙，本次退回无密钥追加）", path)
            _cached_key, _cache_loaded, _cached_path = None, True, path
            _cached_missing = False
            _cached_stamp = _file_stamp(path)
            return None
        key = os.urandom(KEY_BYTES)
        if not _write_file(path, key):
            # 写不下去就不要用一把“重启后消失”的密钥去签事件：那会让新事件
            # 在下次启动时永远无法验证。本次退回无密钥追加，并在状态里暴露。
            _cached_key, _cache_loaded, _cached_path = None, True, path
            _cached_missing = False
            _cached_stamp = _file_stamp(path)
            return None
        _cached_key, _cache_loaded, _cached_path = key, True, path
        _cached_missing = False
        _cached_stamp = _file_stamp(path)
        _known_key_paths.add(path)
        return key


def status() -> str:
    """``available`` / ``missing`` / ``unreadable``。"""
    configured = (os.environ.get(_KEY_ENV) or "").strip()
    if configured:
        return "available" if _decode_env_key(configured) is not None else "unreadable"
    path = key_file_path()
    if not path.exists():
        return "missing"
    if _read_file(path) is None:
        return "unreadable"
    # 状态探查同样证明这把钥匙存在过：之后文件消失不得被重造掩盖。
    with _lock:
        _known_key_paths.add(path)
    return "available"


def active_hash_alg(*, create: bool = True) -> str:
    """本次追加应使用的算法；密钥模式关闭时保持旧行为。

    ``create=False`` 用于“库里已有带密钥事件、但本机密钥丢了”的场景：
    绝不能临时生成一把新钥匙，否则新事件会被签成旧库永远验不过的记录。
    """
    if key_mode() != "on":
        return DEFAULT_HASH_ALG
    return HMAC_ALG if get_key(create=create) is not None else DEFAULT_HASH_ALG


def reset_cache() -> None:
    """测试用：清空进程内缓存（文件/环境变量变化后重新读取）。"""
    global _cached_key, _cache_loaded, _cached_path, _cached_missing, _pad_cache
    global _cached_stamp
    with _lock:
        _cached_key = None
        _cache_loaded = False
        _cached_path = None
        _cached_missing = False
        _cached_stamp = None
        _known_key_paths.clear()
        _pad_cache = None


# --------------------------------------------------------------------------- #
# 注册 HMAC 算法（惰性取密钥；缺密钥时抛 ValueError，由调用方降级）
# --------------------------------------------------------------------------- #

_SHA256_BLOCK = 64
_pad_cache: Optional[tuple[bytes, bytes, bytes]] = None


def _pads_for(key: bytes) -> tuple[bytes, bytes]:
    """缓存 HMAC 的 ipad/opad。

    ``hmac.new`` 每条事件都要重新做一次 key padding；审计是热路径（一次写入
    两次 HMAC），实测换成缓存 pad 的等价实现后 HMAC 成本约降一半。
    """
    global _pad_cache
    cached = _pad_cache
    if cached is not None and cached[0] == key:
        return cached[1], cached[2]
    block_key = key if len(key) <= _SHA256_BLOCK else hashlib.sha256(key).digest()
    block_key = block_key + b"\x00" * (_SHA256_BLOCK - len(block_key))
    ipad = bytes(byte ^ 0x36 for byte in block_key)
    opad = bytes(byte ^ 0x5C for byte in block_key)
    _pad_cache = (key, ipad, opad)
    return ipad, opad


def _keyed_sha256(data: bytes) -> str:
    key = get_key(create=False)
    if key is None:
        raise ValueError("audit chain key is unavailable for hmac-sha256")
    ipad, opad = _pads_for(key)
    inner = hashlib.sha256(ipad + data).digest()
    return hashlib.sha256(opad + inner).hexdigest()


HASH_ALGORITHMS.setdefault(HMAC_ALG, _keyed_sha256)
