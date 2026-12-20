"""TOTP（RFC 6238）唯一权威单出口：pyotp。

全球扩展第十九批分片 A。此前三套并存：gateway/totp 手写 HMAC-SHA1
动态截断、security/authentication pyotp 受保护导入 + 手写回退、两处
各一份密钥生成与 otpauth URI 拼接。pyotp（MIT，已声明、锁 2.10.0）
升基础依赖后，本模块是全仓唯一 TOTP 计算/URI 权威，调用方只保留
各自的存储/重放/限流语义，绝不回落手写实现（缺库即 ImportError
fail-closed，由调用方的既有拒绝路径承接）。

外壳 fail-closed 门（pyotp 本身照收的坏输入在此堵住）：

* 密钥：strip 后全大写、仅 Base32 字母表 + 可选填充、解码 >= 10
  字节（生成密钥为 20 字节；1 字节弱密钥、空密钥、内部空格拒绝）；
* digits 仅 6/7/8、period 1..300 秒、counter 0..2**63-1、bool 不收；
* 验证码：仅容忍空格分组，必须恰好 digits 位 ASCII 数字——带字母
  的码不再靠剥非数字蒙混（旧 gateway 面 ``abc996554xyz`` 可通过）。
"""

from __future__ import annotations

import base64
import hmac
import re
import time
from typing import Optional
from urllib.parse import quote

_SECRET_RE = re.compile(r"^[A-Z2-7]+={0,6}$")
_MIN_SECRET_BYTES = 10
_MAX_COUNTER = 2**63 - 1


def valid_params(digits: int, period: int) -> bool:
    return (
        isinstance(digits, int)
        and not isinstance(digits, bool)
        and digits in (6, 7, 8)
        and isinstance(period, int)
        and not isinstance(period, bool)
        and 1 <= period <= 300
    )


def _normalize_secret(secret: object) -> Optional[str]:
    if not isinstance(secret, str):
        return None
    text = secret.strip().upper()
    if not text or not _SECRET_RE.match(text):
        return None
    try:
        decoded = base64.b32decode(text + "=" * (-len(text) % 8))
    except Exception:  # noqa: BLE001 - 坏密钥就是"验不过"，不是崩溃
        return None
    if len(decoded) < _MIN_SECRET_BYTES:
        return None
    return text.rstrip("=")


def _totp(secret: str, digits: int, period: int):
    import pyotp  # 延迟导入：模块导入不付成本，缺失不回落手写

    return pyotp.TOTP(secret, digits=digits, interval=period)


def generate_secret() -> str:
    """生成 20 字节随机密钥，Base32 去填充（32 字符，与验证器通用）。"""
    import pyotp

    return pyotp.random_base32(length=32)


def provisioning_uri(
    secret: str,
    principal: str,
    issuer: str = "Jarvis",
    *,
    digits: int = 6,
    period: int = 30,
) -> str:
    """otpauth 地址：label 全转义（含 ``/``），参数显式写全保旧契约。"""
    normalized = _normalize_secret(secret)
    if normalized is None or not valid_params(digits, period):
        raise ValueError("invalid TOTP secret or parameters")
    label = f"{quote(str(issuer), safe='')}:{quote(str(principal), safe='')}"
    return (
        f"otpauth://totp/{label}?secret={normalized}"
        f"&issuer={quote(str(issuer), safe='')}"
        f"&algorithm=SHA1&digits={digits}&period={period}"
    )


def code_at_counter(
    secret: object, counter: object, *, digits: int = 6, period: int = 30
) -> Optional[str]:
    """指定时间步的验证码；坏密钥/坏参数返回 ``None``，绝不抛怪值。"""
    normalized = _normalize_secret(secret)
    if normalized is None or not valid_params(digits, period):
        return None
    if (
        not isinstance(counter, int)
        or isinstance(counter, bool)
        or not 0 <= counter <= _MAX_COUNTER
    ):
        return None
    return _totp(normalized, digits, period).generate_otp(counter)


def verify_code_at(
    secret: object,
    code: object,
    *,
    now: Optional[float] = None,
    window: int = 1,
    digits: int = 6,
    period: int = 30,
) -> Optional[int]:
    """校验验证码，返回匹配到的时间步（供重放防护记账）；不匹配 None。"""
    if not isinstance(code, str) or not valid_params(digits, period):
        return None
    normalized_code = code.replace(" ", "")
    if len(normalized_code) != digits or not normalized_code.isascii() \
            or not normalized_code.isdigit():
        return None
    if not isinstance(window, int) or isinstance(window, bool) \
            or not 0 <= window <= 2:
        return None
    moment = time.time() if now is None else float(now)
    step = int(moment // period)
    for offset in range(-window, window + 1):
        expected = code_at_counter(
            secret, step + offset, digits=digits, period=period
        )
        if expected is not None and hmac.compare_digest(expected, normalized_code):
            return step + offset
    return None
