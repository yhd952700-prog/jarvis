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

双引擎唯一权威（319 批 A）：上述外壳判定只在 TS 核心
``sidecar/src/totp-judgement.ts``（IPC ``security.totp``）；本模块
只做本地探针（类型、字符类计数、填充位置、Base32 解码长度、空格
剥离）与 pyotp 计算，密钥/验证码原文不过 IPC。核心不可用即抛错
fail-closed，不编造判定、无 Python 回退判定。
"""

from __future__ import annotations

import base64
import hmac
import time
from typing import Any, Optional
from urllib.parse import quote

_BASE32 = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")


def _judge(method: str, facts: dict[str, Any]) -> bool:
    from src.dual_engine import totp_judgement as contract

    verdict = contract.judge(
        method, contract.GLOBAL_SPACE, facts)
    return verdict["valid"] is True


def _int_facts(prefix: str, value: Any) -> dict[str, Any]:
    # Exact int only: an evil subclass comparison hook
    # fabricated the clamped fact (totp-check-b).
    is_int = type(value) is int
    clamped = 0
    if is_int:
        clamped = max(-10**9, min(10**9, value))
    return {f"{prefix}_is_int": is_int,
            f"{prefix}_value": clamped}


def _params_facts(digits: Any, period: Any) -> dict[str, Any]:
    facts = _int_facts("digits", digits)
    facts.update(_int_facts("period", period))
    return facts


def valid_params(digits: int, period: int) -> bool:
    return _judge("params_gate", _params_facts(digits, period))


_MAX_SECRET_CHARS = 1024


def _secret_facts(secret: Any) -> tuple[dict[str, Any], str]:
    # Exact bounded text only: an evil str subclass strip/
    # upper hook fabricated a valid secret over garbage
    # storage, and a megabyte secret was whole-scanned and
    # Base32-decoded before any bound (totp-check-b).
    if type(secret) is not str or len(secret) > _MAX_SECRET_CHARS:
        return ({
            "secret_is_str": False, "body_len": 0,
            "invalid_body_count": 0,
            "has_internal_padding": False,
            "padding_len": 0, "decode_ok": False,
            "decoded_len": 0,
        }, "")
    text = secret.strip().upper()
    body = text.rstrip("=")
    padding_len = len(text) - len(body)
    decode_ok = True
    decoded_len = 0
    try:
        decoded = base64.b32decode(
            text + "=" * (-len(text) % 8))
        decoded_len = len(decoded)
    except Exception:  # noqa: BLE001 - 坏密钥就是"验不过"
        decode_ok = False
    facts = {
        "secret_is_str": True,
        "body_len": len(body),
        "invalid_body_count": sum(
            1 for char in body
            if char not in _BASE32 and char != "="),
        "has_internal_padding": "=" in body,
        "padding_len": padding_len,
        "decode_ok": decode_ok,
        "decoded_len": decoded_len,
    }
    return facts, body


def _normalize_secret(secret: object) -> Optional[str]:
    facts, body = _secret_facts(secret)
    if not _judge("secret_gate", facts):
        return None
    return body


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
    from src.common.totp_value import label_or_none

    clean_principal = label_or_none(principal)
    clean_issuer = label_or_none(issuer)
    if (normalized is None or not valid_params(digits, period)
            or clean_principal is None or clean_issuer is None):
        raise ValueError("invalid TOTP secret or parameters")
    label = (f"{quote(clean_issuer, safe='')}"
             f":{quote(clean_principal, safe='')}")
    return (
        f"otpauth://totp/{label}?secret={normalized}"
        f"&issuer={quote(clean_issuer, safe='')}"
        f"&algorithm=SHA1&digits={digits}&period={period}"
    )


def code_at_counter(
    secret: str,
    counter: int,
    *,
    digits: int = 6,
    period: int = 30,
) -> Optional[str]:
    """指定时间步的验证码；坏密钥/坏参数返回 ``None``，绝不抛怪值。"""
    normalized = _normalize_secret(secret)
    if normalized is None or not valid_params(digits, period):
        return None
    is_int = type(counter) is int
    facts = {
        "counter_is_int": is_int,
        "counter_sign": (
            (counter > 0) - (counter < 0) if is_int else 0),
        "counter_bit_length": (
            counter.bit_length() if is_int and counter > 0
            else 0),
    }
    if not _judge("counter_gate", facts):
        return None
    return _totp(normalized, digits, period).generate_otp(counter)


def verify_code_at(
    secret: str,
    code: object,
    *,
    now: Optional[float] = None,
    window: int = 1,
    digits: int = 6,
    period: int = 30,
) -> Optional[int]:
    """校验验证码，返回匹配到的时间步（供重放防护记账）；不匹配 None。"""
    # Presented-code judgement delegates to totp_value:
    # shadow digits and copied grouping separators fold to
    # the issued code instead of never matching
    # (code-check 20261228); the TS gate still judges the
    # canonical facts.
    from src.common.totp_value import digit_code_or_none

    if type(digits) is int and 1 <= digits <= 10:
        normalized_code = digit_code_or_none(
            code, min_len=digits, max_len=digits,
            ascii_only=True) or ""
    else:
        normalized_code = ""
    facts = _params_facts(digits, period)
    facts.update(_int_facts("window", window))
    facts.update({
        "code_is_str": isinstance(code, str),
        "code_len": len(normalized_code),
        "code_all_ascii_digit": (
            normalized_code.isascii()
            and normalized_code.isdigit()),
    })
    if not _judge("verify_gate", facts):
        return None
    if now is None:
        moment = time.time()
    else:
        from src.common.totp_value import moment_or_none

        judged = moment_or_none(now)
        if judged is None:
            return None
        moment = judged
    step = int(moment // period)
    for offset in range(-window, window + 1):
        expected = code_at_counter(
            secret, step + offset, digits=digits, period=period
        )
        if expected is not None and hmac.compare_digest(expected, normalized_code):
            return step + offset
    return None
