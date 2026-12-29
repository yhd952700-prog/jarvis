"""TOTP 双重验证 + 备用码（恢复码）：真后端。

Why this module exists
----------------------
账号安全页此前只有改密与"退出其他设备"；双重验证与"查看当前恢复码"都没有
后端。这一模块把两件事一次做真：

* **TOTP 双重验证**：生成密钥 → otpauth 地址 + 二维码 → 输验证码校验通过
  才真正启用 → 启用后登录多一步验证码 → 备用码生成 → 关掉也要验证。
* **查看当前备用码（恢复码）**：只能看到"共几张 / 已用几张 / 还剩几张"
  与生成时间，看不到码本身的明文（明文只在生成/重新生成那一次出现）；
  查看与重新生成都要先再验证一次身份（当前密码或验证器验证码），且写审计。

安全取舍（写在代码里，免得后人"优化"掉）
--------------------------------------
* **密钥与备用码不住账号树**：账号记录是白名单归一化落盘
  （``kernels.identity._persistence._normalize_account_record``），新字段
  会被悄悄丢掉；更重要的是账号树会进备份包。TOTP 材料住在独立文件
  （``config/totp.json`` + ``config/totp.key``，见 :func:`store_path`），
  备份收集只认账号记录与工作区文件，天然不带 TOTP；再加一道防线——
  ``src/upgrade/backups.py`` 的 ``_PROTECTED_BACKUP_NAMES`` 也把这两个
  文件名列进"不得打包"，哪怕有人把工作区指到数据目录也进不去。
* **密钥加密存**：32 字节 AES-GCM 密钥单独存 ``totp.key``（0600），密钥
  本身是随机生成、只写一次；TOTP 密钥用它加密后才落盘，AAD 绑定账号名
  与用途。密钥文件丢了 → 旧密钥解不开 → 用户仍可用备用码登录后重新
  开启（备用码只存哈希，不依赖这把钥匙）。
* **备用码只存哈希**：``_accounts.hash_code``（SHA-256），明文只在生成
  响应里出现一次；用过一张就删一条哈希，一张只能用一次。
* **防重放**：记下最近一次通过的 TOTP 时间步，同一窗口的码第二次提交
  直接拒绝（验证码 30 秒内只能用一次）。
* **查看有门槛**：备用码的张数与重新生成都要密码或验证码二选一再验证；
  失败记审计、记限流；成功也记审计（谁、何时、用什么方式看的）。
* **老恢复码合同不动**：``/v1/accounts/recovery/reset``（密码重置用的
  单张恢复码）不在这里，查看备用码另起接口；那张码只有哈希、看不到明文，
  本模块不碰它。

登录接线见 :mod:`src.gateway.auth` 的 :func:`authenticate`：密码通过后，
若该账号启用了 TOTP，没有 ``totp_code`` 回 401 ``TOTP_REQUIRED``，错码
回 401 ``TOTP_INVALID``，备用码通过则消费一张后放行。

本模块不碰 ``src/gateway/owner_data.py:324`` 与
``src/gateway/local_proof.py:161`` 附近的逻辑（恢复码交接的本机证明），
也不碰网关 code=1 的启动问题。
"""

from __future__ import annotations

import base64
import hmac
import logging
import os
import secrets
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


from src.common.atomic_write import (
    atomic_write_bytes,
    delete_principal_record,
    get_principal_record,
    load_principals_store,
    put_principal_record,
    save_principals_store,
)
from src.common.data_paths import data_root
from ..kernels.identity import _accounts, get_identity_manager
from .account_context import deny
from src.common.fs_permissions import chmod_owner_only as _secure_chmod
from src.common.base64_codec import b64_decode

logger = logging.getLogger(__name__)

#: 验证器品牌名：otpauth 地址与二维码里显示的发行方。
ISSUER = "Jarvis"
#: 待确认密钥的有效期（秒）：扫码后 10 分钟内必须输验证码确认，过期作废。
PENDING_TTL_SECONDS = 600
#: 一次生成的备用码张数。
BACKUP_CODE_COUNT = 8
#: TOTP 码位数与时间步（RFC 6238 出厂口径：6 位 / 30 秒）。
TOTP_DIGITS = 6
TOTP_PERIOD_SECONDS = 30
#: 校验窗口：当前步 ±1（前后各 30 秒，容忍手机与服务端时钟偏差）。
TOTP_WINDOW = 1
#: 同一账号连续验证失败的上限（5 分钟内 5 次），防在线枚举验证码/备用码。
ATTEMPT_LIMIT = 5
ATTEMPT_WINDOW_SECONDS = 300

TOTP_STORE_ENV = "JARVIS_TOTP_STORE_FILE"
TOTP_KEY_ENV = "JARVIS_TOTP_KEY_FILE"

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_STORE_PATH = _REPO_ROOT / "config" / "totp.json"
_DEFAULT_KEY_PATH = _REPO_ROOT / "config" / "totp.key"

#: 备用码字符表：去掉 0/O/1/I，抄写时不易认错。
_BACKUP_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_BACKUP_GROUPS = (4, 4, 4, 4)

_store_lock = threading.RLock()
_attempts: Dict[str, List[float]] = {}
_attempts_lock = threading.Lock()


class TotpError(Exception):
    """TOTP 校验失败（错码 / 重放 / 未启用 / 未设置），不带细节到调用方。"""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class TotpStoreError(Exception):
    """TOTP 存储不可用（文件损坏 / 密钥损坏 / 写不进去）：fail-closed。"""


# --------------------------------------------------------------------------- #
# 路径
# --------------------------------------------------------------------------- #


def store_path() -> str:
    """TOTP 记录文件位置：显式环境变量 > 数据目录 > 仓库 config/（开发）。"""
    explicit = (os.environ.get(TOTP_STORE_ENV) or "").strip()
    if explicit:
        return explicit
    root = data_root()
    if root is not None:
        return str(root / "config" / "totp.json")
    return str(_DEFAULT_STORE_PATH)


def key_path() -> str:
    """AES-GCM 密钥文件位置：与记录文件同口径，永不进备份。"""
    explicit = (os.environ.get(TOTP_KEY_ENV) or "").strip()
    if explicit:
        return explicit
    root = data_root()
    if root is not None:
        return str(root / "config" / "totp.key")
    return str(_DEFAULT_KEY_PATH)


# --------------------------------------------------------------------------- #
# TOTP 核心（pyotp 唯一权威，单出口 src.common.totp_core；本模块只保留
# 存储/重放/限流语义，绝不回落手写 HMAC 实现）
# --------------------------------------------------------------------------- #


def generate_secret() -> str:
    """生成 20 字节随机密钥，Base32（去填充，与验证器 App 通用）。"""
    from src.common.totp_core import generate_secret as _generate

    return _generate()


def provisioning_uri(secret: str, principal: str, issuer: str = ISSUER) -> str:
    """给验证器 App 扫码 / 手动输入的 otpauth 地址。"""
    from src.common.totp_core import provisioning_uri as _uri

    return _uri(secret, principal, issuer, digits=TOTP_DIGITS,
                period=TOTP_PERIOD_SECONDS)


def totp_code_at(secret: str, counter: int, digits: int = TOTP_DIGITS) -> Optional[str]:
    """指定时间步的验证码（测试与窗口校验共用同一实现）。"""
    from src.common.totp_core import code_at_counter

    return code_at_counter(secret, counter, digits=digits,
                           period=TOTP_PERIOD_SECONDS)


def verify_totp_code(
    secret: str, code: str, *, now: Optional[float] = None, window: int = TOTP_WINDOW
) -> Optional[int]:
    """校验验证码，返回匹配到的时间步；不匹配返回 ``None``。

    只认 6 位数字（空格分组容忍，带字母的码拒绝）；备用码走另一条路。
    """
    from src.common.totp_core import verify_code_at

    return verify_code_at(secret, code, now=now, window=window,
                          digits=TOTP_DIGITS, period=TOTP_PERIOD_SECONDS)


def qr_svg_data_uri(otpauth_uri: str) -> Tuple[Optional[str], Optional[str]]:
    """把 otpauth 地址画成二维码（SVG data URI，前端直接当 <img> 用）。

    ``segno`` 是纯 Python 库（BSD-3-Clause，已声明在 pyproject 基础依赖）；
    没装时返回 ``(None, 原因)``，前端退到手动输入密钥——不编一个假图，
    也不把密钥发给任何在线二维码服务。
    """
    try:
        import segno
    except ImportError:
        return None, "二维码生成组件未安装，请在验证器 App 里手动输入密钥"
    try:
        qr = segno.make(otpauth_uri, error="m")
        svg = qr.svg_inline(scale=6, dark="#000000", light="#ffffff")
        return "data:image/svg+xml;utf8," + urllib.parse.quote(svg, safe=""), None
    except Exception as exc:  # noqa: BLE001 - 画不出来就老实说，别拦着设置
        logger.warning("二维码生成失败：%s", exc)
        return None, "二维码生成失败，请在验证器 App 里手动输入密钥"


# --------------------------------------------------------------------------- #
# 备用码
# --------------------------------------------------------------------------- #


def generate_backup_codes(count: int = BACKUP_CODE_COUNT) -> List[str]:
    """生成备用码：每张 16 位，分 4 组显示（``XXXX-XXXX-XXXX-XXXX``）。

    张数经 totp_value 判定（1..32、bool 不收）：垃圾张数此前
    崩溃、负数铸零张、巨大张数是铸造 DoS，现一律 ValueError。
    """
    from src.common.totp_value import backup_count_or_none

    judged = backup_count_or_none(count)
    if judged is None:
        raise ValueError("invalid backup code count")
    codes = []
    seen = set()
    while len(codes) < judged:
        raw = "".join(secrets.choice(_BACKUP_ALPHABET) for _ in range(16))
        # Unique within the batch (totp-check-b): a duplicate
        # pair burns together on first use and short-changes
        # the user one code.
        if raw in seen:
            continue
        seen.add(raw)
        codes.append("-".join(raw[i: i + 4] for i in range(0, 16, 4)))
    return codes


def _canonical_backup_code(code: str) -> str:
    """备用码的比对形态：去横线/空格、全大写——抄的时候少打横线也能用。

    判定委托 totp_value：横线/空格以外的字符不再被剥掉蒙混
    （``!!CODE!!`` 此前照样匹配），形状不对回空串永不匹配。
    """
    from src.common.totp_value import backup_code_canonical_or_none

    return backup_code_canonical_or_none(code) or ""


def _hash_backup_code(code: str) -> str:
    return _accounts.hash_code(_canonical_backup_code(code))


def _backup_code_index(hashes: List[str], code: str) -> Optional[int]:
    if not _canonical_backup_code(code):
        return None
    target = _hash_backup_code(code)
    for index, stored in enumerate(hashes):
        if type(stored) is not str:
            continue
        if hmac.compare_digest(stored.encode("utf-8"), target.encode("utf-8")):
            return index
    return None


def _judged_backup_hash(stored: Any) -> str:
    """Stored backup hash canonical or empty.

    Upper/padded/encoded spellings of the same digest are
    the same code (code-check-b); judgement delegates to
    the invite stored-hash authority.
    """
    from src.common.invite_value import stored_code_hash_or_empty

    return stored_code_hash_or_empty(stored)


def _backup_remaining_count(hashes: List[str]) -> int:
    """Distinct judged backup hashes; garbage never counts."""
    return len({
        judged for judged in map(_judged_backup_hash, hashes)
        if judged})


def _backup_code_indices(hashes: List[str], code: str) -> List[int]:
    """Every row carrying this code (code-check 20261228).

    Duplicate stock hash rows let one backup code be spent
    twice; consuming a code burns all its rows, including
    upper/padded/encoded spellings of the same digest
    (code-check-b).
    """
    if not _canonical_backup_code(code):
        return []
    target = _hash_backup_code(code)
    return [
        index for index, stored in enumerate(hashes)
        if _judged_backup_hash(stored)
        and hmac.compare_digest(
            _judged_backup_hash(stored).encode("utf-8"),
            target.encode("utf-8"))
    ]


# --------------------------------------------------------------------------- #
# 加密与存储
# --------------------------------------------------------------------------- #


def _load_or_create_key() -> bytes:
    """读 AES-GCM 密钥；没有就生成一把 32 字节的写下（0600，只写一次）。

    totp-check-b: symlink/FIFO/目录不是密钥文件——链接照读
    穿、FIFO 挂死登录面；存量 0644 密钥读时收紧 0600
    （与订阅库同口径），读有界不整读巨文件。
    """
    import stat as _stat

    path = Path(key_path())
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        info = None
    except OSError as exc:
        raise TotpStoreError(f"无法读取 TOTP 密钥文件：{exc}") from exc
    if info is not None:
        if not _stat.S_ISREG(info.st_mode):
            raise TotpStoreError(
                "TOTP 密钥文件损坏（不是普通文件），请删除后重新开启双重验证")
        try:
            with open(path, "rb") as handle:
                key = handle.read(64)
            _secure_chmod(str(path))
        except OSError as exc:
            raise TotpStoreError(f"无法读取 TOTP 密钥文件：{exc}") from exc
        if len(key) != 32:
            raise TotpStoreError("TOTP 密钥文件损坏（长度不对），请删除后重新开启双重验证")
        return key
    key = secrets.token_bytes(32)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(str(path), key)
        _secure_chmod(str(path))
    except OSError as exc:
        raise TotpStoreError(f"无法保存 TOTP 密钥文件：{exc}") from exc
    return key


def _encrypt_secret(principal: str, secret: str) -> str:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    key = _load_or_create_key()
    nonce = secrets.token_bytes(12)
    aad = f"totp-secret-v1:{principal}".encode("utf-8")
    blob = AESGCM(key).encrypt(nonce, secret.encode("utf-8"), aad)
    return base64.b64encode(nonce + blob).decode("ascii")


def _decrypt_secret(principal: str, stored: str) -> Optional[str]:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    # Exact bounded text only (totp-check-b): a container
    # rode str() repr into the decoder and an oversize
    # stored blob was whole-decoded on every login.
    if type(stored) is not str or len(stored) > 4096:
        return None
    try:
        raw = b64_decode(stored.encode("ascii"))
        nonce, blob = raw[:12], raw[12:]
        key = _load_or_create_key()
        aad = f"totp-secret-v1:{principal}".encode("utf-8")
        return AESGCM(key).decrypt(nonce, blob, aad).decode("utf-8")
    except Exception:  # noqa: BLE001 - 解不开就是"没有可用密钥"，不展开原因
        logger.warning("TOTP 密钥解密失败 principal=%s", principal)
        return None


def _empty_record() -> Dict[str, Any]:
    return {
        "enabled": False,
        "secret_enc": "",
        "enabled_at": None,
        "backup_hashes": [],
        "backup_total": 0,
        "backup_generated_at": None,
        "backup_last_used_at": None,
        "pending_secret_enc": None,
        "pending_expires_at": None,
        "last_used_step": None,
    }


def _load_store() -> Dict[str, Any]:
    return load_principals_store(
        store_path(), label="TOTP ", error_type=TotpStoreError)


def _save_store(data: Dict[str, Any]) -> None:
    save_principals_store(
        store_path(), data, error_type=TotpStoreError, error_label=" TOTP")


def _get_record(principal: str) -> Dict[str, Any]:
    """读一条记录（不存在返回空记录的副本；调用方改完要自己调 ``_put_record``）。"""
    return get_principal_record(
        store_path(), principal, _empty_record(),
        label="TOTP ", error_type=TotpStoreError)


def _put_record(principal: str, record: Dict[str, Any]) -> None:
    put_principal_record(
        store_path(), principal, record,
        label="TOTP ", error_type=TotpStoreError,
        save_error_type=TotpStoreError, save_error_label=" TOTP")


def _delete_record(principal: str) -> None:
    delete_principal_record(
        store_path(), principal,
        label="TOTP ", error_type=TotpStoreError,
        save_error_type=TotpStoreError, save_error_label=" TOTP")


# --------------------------------------------------------------------------- #
# 限流与审计
# --------------------------------------------------------------------------- #


def _attempt_key(principal: str) -> str:
    """限流桶身份与记录查找同口径（totp-check-b）。

    记录读面经 principal 权威折叠影子/``human:`` 拼写，
    限流桶此前原文分桶——换个拼写就是新桶，5 次上限
    形同虚设。判定不了的拼写共用空桶 fail-closed。
    """
    from src.common.principal_names import principal_or_none

    return principal_or_none(principal) or ""


def _sweep_attempts(now: float) -> None:
    """清掉过期桶，限流表不随主体数无界长（totp-check-b）。"""
    if len(_attempts) <= 1024:
        return
    for key in list(_attempts):
        hits = [t for t in _attempts[key]
                if now - t < ATTEMPT_WINDOW_SECONDS]
        if hits:
            _attempts[key] = hits
        else:
            del _attempts[key]


def _reserve_attempt(principal: str) -> float:
    """原子预留一次校验尝试：检查与计数同一把锁，先到先得。

    旧顺序是锁外 check、校验失败才 record——并发突发全部先过
    check 再在 _store_lock 后逐个记账，ATTEMPT_LIMIT 在并发下
    失效（与登录节流 _reserve_login_attempt 同类，
    ratelimit-sweep 2026-12-26）。预留先记进窗口：真失败留作
    失败记录，成功整键清零，非猜测结果（未启用/不可用/记录
    损坏）由调用方 _release_attempt 精确释放自己那条。
    返回预留时间戳供释放定位。
    """
    now = time.time()
    key = _attempt_key(principal)
    with _attempts_lock:
        _sweep_attempts(now)
        hits = [t for t in _attempts.get(key, []) if now - t < ATTEMPT_WINDOW_SECONDS]
        if len(hits) >= ATTEMPT_LIMIT:
            _attempts[key] = hits
            raise deny(
                429,
                "TOTP_RATE_LIMITED",
                "尝试次数过多，请 5 分钟后再试。",
            )
        hits.append(now)
        _attempts[key] = hits
        return now


def _release_attempt(principal: str, stamp: float) -> None:
    """释放自己那条预留（非猜测结果不占失败名额）。"""
    key = _attempt_key(principal)
    with _attempts_lock:
        hits = _attempts.get(key, [])
        if stamp in hits:
            hits.remove(stamp)
            _attempts[key] = hits


def _check_rate_limit(principal: str) -> None:
    # 兼容保留：只查不预留的旧入口已无生产调用，新代码走
    # _reserve_attempt（check/record 分离即并发绕过）。
    now = time.time()
    key = _attempt_key(principal)
    with _attempts_lock:
        hits = [t for t in _attempts.get(key, []) if now - t < ATTEMPT_WINDOW_SECONDS]
        _attempts[key] = hits
        if len(hits) >= ATTEMPT_LIMIT:
            raise deny(
                429,
                "TOTP_RATE_LIMITED",
                "尝试次数过多，请 5 分钟后再试。",
            )


def _record_failure(principal: str) -> None:
    with _attempts_lock:
        _attempts.setdefault(_attempt_key(principal), []).append(time.time())


def _clear_failures(principal: str) -> None:
    with _attempts_lock:
        _attempts.pop(_attempt_key(principal), None)


def reset_rate_limit() -> None:
    """测试用：清掉进程内限流计数。"""
    with _attempts_lock:
        _attempts.clear()


def _audit_totp(
    *,
    action: str,
    principal: str,
    outcome: str,
    details: Optional[Dict[str, Any]] = None,
    error_code: str = "",
    actor: Optional[str] = None,
    target: Optional[str] = None,
) -> bool:
    """写一条 TOTP 审计（哈希链，与账号事件同一条流）。

    细节里永远不带密钥、验证码、备用码明文。审计写失败不阻断业务，
    返回值让调用方在响应里如实告知。

    默认 actor 与 target 都是 ``principal``（自己动自己的 TOTP）；主账号
    帮子账号重置时（``totp_admin_reset``）显式传 ``actor=主账号``、
    ``target=子账号``，审计链里才能查到"谁对谁做的"。
    """
    effective_actor = actor or principal
    effective_target = target or principal
    payload: Dict[str, Any] = {
        "action": f"account.totp.{action}",
        "actor": effective_actor,
        "target": effective_target,
    }
    if error_code:
        # 审计脱敏规则会把全大写多段常量当环境变量名：落小写原因。
        payload["error_code"] = error_code.lower()
    if details:
        payload.update(details)
    try:
        return bool(
            get_identity_manager().record_event(
                action=f"account.totp.{action}",
                actor=effective_actor,
                target=effective_target,
                outcome=outcome,
                details=payload,
            )
        )
    except Exception as exc:  # noqa: BLE001 - 审计不可用不阻断业务
        logger.warning("TOTP 审计写入失败 action=%s：%s", action, exc)
        return False


# --------------------------------------------------------------------------- #
# 登录用的服务函数（供 src.gateway.auth 调用）
# --------------------------------------------------------------------------- #


def _judged_enabled(record: Dict[str, Any]) -> bool:
    """记录 enabled 判定：恰好 True/False，畸形抛 TotpStoreError。

    ``"false"``/``1`` 此前按真值读成已开启；畸形记录与
    last_used_step 同口径 fail-closed，登录面转 503。
    """
    from src.common.totp_value import record_enabled_or_none

    enabled = record_enabled_or_none(record)
    if enabled is None:
        raise TotpStoreError("TOTP 记录损坏（enabled 类型不对）")
    return enabled


def is_totp_enabled(principal: str) -> bool:
    """该账号是否开启了双重验证。存储损坏时抛错（fail-closed，不当作未开启）。"""
    with _store_lock:
        return _judged_enabled(_get_record(principal))


def backup_codes_remaining(principal: str) -> int:
    with _store_lock:
        record = _get_record(principal)
    from src.common.totp_value import record_enabled_or_none

    if record_enabled_or_none(record) is not True:
        return 0
    hashes = record.get("backup_hashes")
    if not isinstance(hashes, list):
        return 0
    # Duplicate/spelling-variant rows are one code, and
    # garbage rows never count (code-check / code-check-b).
    return _backup_remaining_count(hashes)


def verify_login_second_factor(
    principal: str, code: str, *, now: Optional[float] = None
) -> Tuple[str, Optional[int]]:
    """登录第二步校验。

    返回 ``(方式, 备用码余量)``：方式为 ``"totp"`` 或 ``"backup_code"``；
    备用码通过时余量为用完这张后还剩几张，TOTP 通过时为 ``None``。
    失败抛 :class:`TotpError`（``reason`` 为 ``invalid`` / ``replay`` /
    ``not_enabled`` / ``unavailable``）。
    """
    # 限流：校验前原子预留（检查+计数同锁），真失败留账、
    # 成功清账、非猜测结果释放预留。
    stamp = _reserve_attempt(principal)
    try:
        return _verify_reserved(principal, code, now=now)
    except TotpError as exc:
        if exc.reason not in ("invalid", "replay"):
            _release_attempt(principal, stamp)
        raise
    except BaseException:
        _release_attempt(principal, stamp)
        raise


def _verify_reserved(
    principal: str, code: str, *, now: Optional[float] = None
) -> Tuple[str, Optional[int]]:
    with _store_lock:
        record = _get_record(principal)
        if not _judged_enabled(record):
            raise TotpError("not_enabled")
        secret = _decrypt_secret(principal, str(record.get("secret_enc") or ""))
        if secret is None:
            raise TotpError("unavailable")
        # 记录字段畸形 (merge_known_fields 只认键不验类型) 一律
        # fail-closed 抛 TotpStoreError, authenticate 转 503; 此前
        # int()/list().pop 抛错未捕获回 500, 两面不一致。
        last_used = record.get("last_used_step")
        if last_used is not None and (
                isinstance(last_used, bool)
                or not isinstance(last_used, int)
                or last_used < 0):
            raise TotpStoreError("TOTP 记录损坏（last_used_step 类型不对）")
        # A future last_used_step is a malformed record, not
        # a replay: reading it as replay locked the account
        # out forever with a misleading reason
        # (code-check 20261228). Garbage ``now`` keeps the
        # existing backup-code path (verify refuses TOTP).
        from src.common.totp_value import moment_or_none

        moment = moment_or_none(now) if now is not None \
            else time.time()
        if last_used is not None and moment is not None and \
                last_used > int(moment // TOTP_PERIOD_SECONDS) \
                + TOTP_WINDOW:
            raise TotpStoreError(
                "TOTP 记录损坏（last_used_step 在未来）")
        backup_hashes = record.get("backup_hashes")
        if backup_hashes is None:
            backup_hashes = []
        if not isinstance(backup_hashes, list):
            raise TotpStoreError("TOTP 记录损坏（backup_hashes 类型不对）")
        counter = verify_totp_code(secret, code, now=now)
        if counter is not None:
            if last_used is not None and counter <= last_used:
                # 预留已计作一次失败，不重复记账。
                raise TotpError("replay")
            record["last_used_step"] = counter
            _put_record(principal, record)
            _clear_failures(principal)
            return ("totp", None)
        indices = _backup_code_indices(backup_hashes, code)
        if indices:
            # Burn every duplicate row of this code.
            for index in reversed(indices):
                backup_hashes.pop(index)
            record["backup_hashes"] = backup_hashes
            record["backup_last_used_at"] = time.strftime(
                "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
            )
            _put_record(principal, record)
            _clear_failures(principal)
            return ("backup_code", _backup_remaining_count(
                record["backup_hashes"]))
        # 预留已计作一次失败，不重复记账。
        raise TotpError("invalid")


# --------------------------------------------------------------------------- #
# 恢复码重置后一并关双重验证（任务 4(a)）
# --------------------------------------------------------------------------- #


def disable_totp_after_recovery(principal: str) -> Dict[str, Any]:
    """恢复码重置成功后关掉**该账号**的双重验证。

    恢复码本来就是开锁的最后手段：验证器丢了、备用码也丢了，用户只能靠
    恢复码重新进来；如果 TOTP 还开着，进来之后照样被第二步拦住，等于彻底
    锁死。所以"用恢复码重置密码"必须一并关掉 TOTP，之后用户重新绑定验证器。

    只关 ``principal`` 自己的 TOTP：调用方（恢复重置钩子）从重置成功的响应
    里取 ``account.principal``，绝不按请求体里的任何名字关别人的。

    故意**不吊销**该账号的其他令牌：恢复重置刚签发的新令牌就是用户这次的
    登录，吊销全部会把新令牌一起杀掉，用户进不来。旧会话 15 分钟后自然过期，
    且密码已经换了，刷新令牌续期也要重新登录。
    """
    with _store_lock:
        record = _get_record(principal)
        if not _judged_enabled(record):
            return {"was_enabled": False, "disabled": False, "audit_written": True}
        hashes = record.get("backup_hashes")
        had_backup_codes = isinstance(hashes, list) and len(hashes) > 0
        _delete_record(principal)
    _clear_failures(principal)
    written = _audit_totp(
        action="disabled",
        principal=principal,
        outcome="allowed",
        details={
            "reason": "recovery_reset",
            "verified_with": "recovery_code",
            "had_backup_codes": had_backup_codes,
        },
    )
    return {"was_enabled": True, "disabled": True, "audit_written": written}


# 管理端点（status/setup/disable/backup-codes）已随 MyAccountSecurity 页退役
# （Hughes 2026-12-17 批准：前端没了、没人用的后端删干净）。
# 本模块只保留登录第二因子校验与恢复重置钩子（auth/main 共用）。
