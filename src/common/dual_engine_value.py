"""双引擎 IPC 形状判定唯一权威（dual-engine-check 2026-12-27）。

protocol/client 共用：回环字面 IP、端口、token、超时、错误字段、
签名输入、Node 版本。垃圾一律读 None/False，调用方决定 raise 还是
拒绝，绝不 repr 骑行、绝不把 int/bytes/容器读成合法身份。
与 common.loopback 的区别不变：这里是 sidecar 栅栏的严格字面 IP
判定（不认 localhost 名字、简写形、方括号、zone id）。

dual-check-b 续批：全 exact 类型（evil 子类 strip/encode/len/format/
__float__ 钩子永不跑，判定值永不带子类），secret 形与 bidi 控制符
身份/消息/路径一律拒绝（secret 形委托 redaction.contains_secret）。
"""
from __future__ import annotations

import ipaddress
import math
import os
import re
from pathlib import Path, PosixPath, WindowsPath
from typing import Any

from src.common.redaction import contains_secret

MAX_TIMEOUT_S = 3600.0
MAX_TOKEN_LEN = 4096
MIN_TOKEN_LEN = 32
MAX_MESSAGE_LEN = 2048
MAX_BODY_LEN = 16 * 1024 * 1024
_NODE_VERSION = re.compile(
    r"^v(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})$")
_BIDI_CONTROLS = frozenset(
    "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069\ufeff")
_PATH_TYPES = (Path, PosixPath, WindowsPath)


def _exact_text(value: Any) -> str | None:
    return value if type(value) is str else None


def _has_bidi(text: str) -> bool:
    return any(ch in _BIDI_CONTROLS for ch in text)


def _encodable(text: str) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def clean_loopback_host(value: Any) -> str | None:
    """字面回环 IP 字符串；int/bytes/名字/简写/空白一律 None。"""
    text = _exact_text(value)
    if text is None or not text or len(text) > 64:
        return None
    if text != text.strip() or "%" in text:
        return None
    try:
        parsed = ipaddress.ip_address(text)
    except ValueError:
        return None
    return text if parsed.is_loopback else None


def clean_port(value: Any) -> int | None:
    if type(value) is not int:
        return None
    return value if 1 <= value <= 65535 else None


def clean_token(value: Any) -> str | None:
    text = _exact_text(value)
    if text is None:
        return None
    if not MIN_TOKEN_LEN <= len(text) <= MAX_TOKEN_LEN:
        return None
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in text):
        return None
    if _has_bidi(text) or not _encodable(text):
        return None
    return text


def clean_timeout_s(value: Any) -> float | None:
    if type(value) not in (int, float):
        return None
    timeout = float(value)
    if not math.isfinite(timeout) or not 0 < timeout <= MAX_TIMEOUT_S:
        return None
    return timeout


def clean_status(value: Any) -> int | None:
    """HTTP 状态：None 合法（无状态），其余只认真 int 100..599。"""
    if value is None:
        return None
    if type(value) is not int:
        return -1
    return value if 100 <= value <= 599 else -1


def clean_message(value: Any) -> str | None:
    text = _exact_text(value)
    if text is None:
        return None
    # 代理字符等不可编码文本清洗掉，错误路径本身永不崩；有界截断。
    # secret 形/bidi 消息整条拒绝：调用方回中性文案，绝不骑行上屏/落盘。
    cleaned = text.encode("utf-8", "replace").decode("utf-8")
    cleaned = cleaned[:MAX_MESSAGE_LEN]
    if _has_bidi(cleaned) or contains_secret(cleaned):
        return None
    return cleaned


def clean_body(value: Any) -> bytes | None:
    if type(value) is not bytes or len(value) > MAX_BODY_LEN:
        return None
    return value


# 2100-01-01 epoch ms：签名时间戳天文值不读合法（重放窗口判定在
# sidecar 侧，这里只封形状上界）。
MAX_TIMESTAMP_MS = 4102444800000


def clean_timestamp_ms(value: Any) -> int | None:
    if type(value) is not int:
        return None
    return value if 0 <= value <= MAX_TIMESTAMP_MS else None


def _clean_id_text(value: Any, minimum: int, maximum: int) -> str | None:
    text = _exact_text(value)
    if text is None or not minimum <= len(text) <= maximum:
        return None
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in text):
        return None
    if _has_bidi(text) or not _encodable(text) or contains_secret(text):
        return None
    return text


def clean_nonce(value: Any) -> str | None:
    return _clean_id_text(value, 16, 128)


def clean_request_id(value: Any) -> str | None:
    return _clean_id_text(value, 1, 128)


def clean_node_version(value: Any) -> tuple[int, int, int] | None:
    text = _exact_text(value)
    if text is None or len(text) > 32:
        return None
    match = _NODE_VERSION.fullmatch(text)
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)),
            int(match.group(3)))


MAX_PATH_LEN = 4096
MAX_BUDGET_COUNT = 1000


def _clean_path_text(value: Any) -> str | None:
    text = _exact_text(value)
    if text is None:
        return None
    if not text.strip() or len(text) > MAX_PATH_LEN:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    if _has_bidi(text) or not _encodable(text) or contains_secret(text):
        return None
    return text


def clean_executable(value: Any) -> str | None:
    """Node 可执行身份：真文本、无控制字符；容器/bytes/空一律 None。"""
    return _clean_path_text(value)


def clean_fs_path(value: Any) -> str | None:
    """配置路径：exact str 或具体 Path 类型，其余（含 evil PathLike）None。"""
    if type(value) is str:
        return _clean_path_text(value)
    if type(value) in _PATH_TYPES:
        return _clean_path_text(os.fspath(value))
    return None


def clean_budget_count(value: Any, minimum: int) -> int | None:
    """重启/探针预算计数：真 int 且有界，天文值不读合法预算。"""
    if type(value) is not int or type(minimum) is not int:
        return None
    return value if minimum <= value <= MAX_BUDGET_COUNT else None


MAX_IDENTITY_LEN = 128
MAX_OP_LEN = 64
MAX_PAYLOAD_STRING_LEN = 1_000_000
MAX_PAYLOAD_KEY_LEN = 256


def clean_identity(value: Any, maximum: int = MAX_IDENTITY_LEN) -> str | None:
    """Space/employee/approval/op identity: bounded single-token text.

    Whitespace-padded, control-char, surrogate, container and
    astronomical identities read None instead of riding IPC,
    audit or error echoes (dual-check residual). Exact str only,
    secret-shaped and bidi identities read None (dual-check-b).
    """
    if type(maximum) is not int or not 1 <= maximum <= 4096:
        return None
    text = _exact_text(value)
    if text is None or not text or len(text) > maximum:
        return None
    if text != text.strip():
        return None
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in text):
        return None
    if _has_bidi(text) or not _encodable(text) or contains_secret(text):
        return None
    return text
