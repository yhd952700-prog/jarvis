"""双引擎 IPC 形状判定唯一权威（dual-engine-check 2026-12-27）。

protocol/client 共用：回环字面 IP、端口、token、超时、错误字段、
签名输入、Node 版本。垃圾一律读 None/False，调用方决定 raise 还是
拒绝，绝不 repr 骑行、绝不把 int/bytes/容器读成合法身份。
与 common.loopback 的区别不变：这里是 sidecar 栅栏的严格字面 IP
判定（不认 localhost 名字、简写形、方括号、zone id）。
"""
from __future__ import annotations

import ipaddress
import math
import re
from typing import Any

MAX_TIMEOUT_S = 3600.0
MAX_TOKEN_LEN = 4096
MIN_TOKEN_LEN = 32
MAX_MESSAGE_LEN = 2048
MAX_BODY_LEN = 16 * 1024 * 1024
_NODE_VERSION = re.compile(
    r"^v(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})$")


def clean_loopback_host(value: Any) -> str | None:
    """字面回环 IP 字符串；int/bytes/名字/简写/空白一律 None。"""
    if not isinstance(value, str) or not value or len(value) > 64:
        return None
    if value != value.strip() or "%" in value:
        return None
    try:
        parsed = ipaddress.ip_address(value)
    except ValueError:
        return None
    return value if parsed.is_loopback else None


def clean_port(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 65535 else None


def clean_token(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    if not MIN_TOKEN_LEN <= len(value) <= MAX_TOKEN_LEN:
        return None
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def clean_timeout_s(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    timeout = float(value)
    if not math.isfinite(timeout) or not 0 < timeout <= MAX_TIMEOUT_S:
        return None
    return timeout


def clean_status(value: Any) -> int | None:
    """HTTP 状态：None 合法（无状态），其余只认真 int 100..599。"""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        return -1
    return value if 100 <= value <= 599 else -1


def clean_message(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    # 代理字符等不可编码文本清洗掉，错误路径本身永不崩；有界截断。
    text = value.encode("utf-8", "replace").decode("utf-8")
    return text[:MAX_MESSAGE_LEN]


def clean_body(value: Any) -> bytes | None:
    if not isinstance(value, bytes) or len(value) > MAX_BODY_LEN:
        return None
    return value


def clean_timestamp_ms(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 2**63 - 1 else None


def _clean_id_text(value: Any, minimum: int, maximum: int) -> str | None:
    if not isinstance(value, str) or not minimum <= len(value) <= maximum:
        return None
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def clean_nonce(value: Any) -> str | None:
    return _clean_id_text(value, 16, 128)


def clean_request_id(value: Any) -> str | None:
    return _clean_id_text(value, 1, 128)


def clean_node_version(value: Any) -> tuple[int, int, int] | None:
    if not isinstance(value, str) or len(value) > 32:
        return None
    match = _NODE_VERSION.fullmatch(value)
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)),
            int(match.group(3)))


MAX_PATH_LEN = 4096
MAX_BUDGET_COUNT = 1000


def _clean_path_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    if not value.strip() or len(value) > MAX_PATH_LEN:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def clean_executable(value: Any) -> str | None:
    """Node 可执行身份：真文本、无控制字符；容器/bytes/空一律 None。"""
    return _clean_path_text(value)


def clean_fs_path(value: Any) -> str | None:
    """配置路径文本：str 或 PathLike（__fspath__ 真 str），其余 None。"""
    if isinstance(value, str):
        return _clean_path_text(value)
    fspath = getattr(value, "__fspath__", None)
    if fspath is None:
        return None
    try:
        raw = fspath()
    except Exception:
        return None
    return _clean_path_text(raw)


def clean_budget_count(value: Any, minimum: int) -> int | None:
    """重启/探针预算计数：真 int 且有界，天文值不读合法预算。"""
    if isinstance(value, bool) or not isinstance(value, int):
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
    audit or error echoes (dual-check residual).
    """
    if not isinstance(value, str) or not value or len(value) > maximum:
        return None
    if value != value.strip():
        return None
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value
