"""回呼判定唯一权威（callback-check，2026-12-26）。

入站 webhook（Telegram/Twilio 归一化与验签）与出站 webhook
投递（be_suggest_c WebhookDeliveryStore）此前各写一套形状判定：
嵌套字段非 dict 直接 AttributeError 崩 500、非字符串正文被
``str()`` 化成 repr 消息、inf 日期原样落、空白 Secret 能验过、
出站 enqueue 任意 URL（含回环/元数据/file/userinfo）原样落盘
待投递、302/bool 状态码被读成投递成功、已投递可重放重复发送。

本模块是全仓唯一的「回呼字段怎么判」出口：

- 容器形状先判（dict_or_empty），坏形状读空不崩。
- id/标签/正文只认字符串（id 另认 int），有界单行，拒绝不截断、
  不 repr；正文超界读 None（截断可能拼出假审批指令）。
- 审批 id 单 token 有界；epoch 有限有界、bool 拒绝。
- Telegram Secret 按官方字符集判定，空白/带空格的配置读未配
  （fail-closed），不让 ``" "`` 成为可猜的密钥。
- 出站 URL 只收 http/https、无 userinfo/fragment、≤2048；
  字面 IP 必须是公网地址（回环/私网/链路本地/保留一律拒绝，
  与 RSS 本机源拒绝口径一致）。域名 DNS/重定向逐跳复检仍归
  net_guard/redirect_guard 既有权威，投递真实发送前执行。
- 投递 payload 必须是 dict、JSON 可序列化、≤256KiB；
  状态码只认 int（bool 拒绝），只有 2xx 算投递成功。
"""

from __future__ import annotations

import ipaddress
import json
import math
import re
from typing import Any, Dict, Optional

__all__ = [
    "MAX_CALLBACK_TEXT",
    "MAX_WEBHOOK_PAYLOAD_BYTES",
    "MAX_WEBHOOK_URL",
    "approval_id_or_none",
    "callback_id_or_empty",
    "callback_label_or_empty",
    "callback_text_or_none",
    "dict_or_empty",
    "epoch_or_zero",
    "http_status_or_none",
    "is_delivered_status",
    "telegram_secret_or_none",
    "webhook_payload_text_or_none",
    "webhook_url_or_none",
]

MAX_CALLBACK_TEXT = 10000
MAX_WEBHOOK_URL = 2048
MAX_WEBHOOK_PAYLOAD_BYTES = 256 * 1024
_MAX_ID = 128
_MAX_LABEL = 128
_MAX_EPOCH = 4102444800.0  # 2100-01-01 UTC
_TELEGRAM_SECRET_RE = re.compile(r"^[A-Za-z0-9_-]{1,256}$")
_TOKEN_RE = re.compile(r"^\S{1,128}$")


def dict_or_empty(value: Any) -> Dict[str, Any]:
    """容器形状先判：非 dict 读空 dict，不崩调用方。"""
    return value if isinstance(value, dict) else {}


def _single_line(value: Any, limit: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    return text


def callback_id_or_empty(value: Any) -> str:
    """平台 id（chat/from/message）：str/int 单 token 有界，坏读空。"""
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        value = str(value)
    text = _single_line(value, _MAX_ID)
    if text is None or any(ch.isspace() for ch in text):
        return ""
    return text


def callback_label_or_empty(value: Any) -> str:
    """发送者标签：字符串单行有界，坏读空（调用方回退 id）。"""
    return _single_line(value, _MAX_LABEL) or ""


def callback_text_or_none(value: Any) -> Optional[str]:
    """入站正文：字符串、去空白非空、≤10000；超界/非字符串读 None。"""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_CALLBACK_TEXT:
        return None
    return text


def approval_id_or_none(value: Any) -> Optional[str]:
    """审批 id：单 token ≤128、无空白控制字符，坏读 None。"""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not _TOKEN_RE.match(text):
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    return text


def epoch_or_zero(value: Any) -> float:
    """平台时间 epoch 秒：有限有界数字，bool/inf/负/巨值读 0。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= _MAX_EPOCH:
        return 0.0
    return number


def telegram_secret_or_none(value: Any) -> Optional[str]:
    """Telegram Secret Token：官方字符集 [A-Za-z0-9_-]{1,256}。

    配置带首尾空白先去空白再判；空白/含空格/超长读未配
    （fail-closed），绝不让可猜的空白成为密钥。
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if _TELEGRAM_SECRET_RE.match(text) else None


def webhook_url_or_none(value: Any) -> Optional[str]:
    """出站 webhook URL 形状+字面地址判定（不做 DNS）。

    只收 http/https、无 userinfo/fragment、≤2048；字面 IP
    必须是公网地址。域名解析与重定向复检在真实发送前走
    net_guard/redirect_guard 既有权威。
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_WEBHOOK_URL:
        return None
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(text, allowed_schemes=("http", "https"))
    except UrlParseError:
        return None
    if parsed.has_userinfo or parsed.has_fragment or not parsed.host_ascii:
        return None
    if parsed.is_ip:
        try:
            address = ipaddress.ip_address(parsed.host_ascii)
        except ValueError:
            return None
        if not address.is_global:
            return None
    return text


def webhook_payload_text_or_none(value: Any) -> Optional[str]:
    """投递 payload：dict、JSON 可序列化、≤256KiB，坏读 None。"""
    if not isinstance(value, dict):
        return None
    try:
        text = json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return None
    if len(text.encode("utf-8")) > MAX_WEBHOOK_PAYLOAD_BYTES:
        return None
    return text


def http_status_or_none(value: Any) -> Optional[int]:
    """响应状态码：只认 int 100..599，bool/字符串/垃圾读 None。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 100 <= value <= 599 else None


def is_delivered_status(value: Any) -> bool:
    """只有 2xx 算投递成功；3xx 不跟随、不冒充已送达。"""
    status = http_status_or_none(value)
    return status is not None and 200 <= status <= 299
