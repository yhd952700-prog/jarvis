"""上传会话形状判定唯一权威（upload-check 2026-12-27）。

此前 tus 会话记录从磁盘 JSON 原样载入：内层 ``id`` 可写成
``../../victim``，discard/finalize 拿它拼路径删/搬 tus 目录外
文件；``length`` 容器崩 ``int()``、字符串/bool/负数/天文数照收
（篡改 length 绕 10MB 上限续传灌盘）；``expires_at`` 容器/inf
崩过期头；filename/path/account/principal 容器直达路由判定。
垃圾 upload id 在 HEAD/PATCH/DELETE 抛 ValueError 变 500，
不是中性 404。Upload-Metadata 对数/键/值无界、重复键后者
静默覆盖。

现记录载入同一判定：内层 id 必须与文件名 id 逐字一致，
length 只认上限内真整数，文本有界真类型、时刻有限数，
未知键丢弃，垃圾整体 fail-closed（None）。metadata 上限
常量在此，解析仍归 tus 协议层。
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, Optional

_ID_RE = re.compile(r"^[0-9a-f]{32}$")

MAX_METADATA_PAIRS = 32
MAX_METADATA_KEY = 64
MAX_METADATA_VALUE = 4096
# Raw header bound checked before splitting: 32 pairs of a 64-char
# key plus a base64 4096-byte value fit well under this.
MAX_METADATA_RAW = 200_000
# On-disk session record bound checked before json parsing.
MAX_RECORD_BYTES = 65_536
# Clock skew tolerated when judging session timestamps against now.
MAX_CLOCK_SKEW = 300.0

# 2100-01-01 UTC; session timestamps beyond this are tampering.
_MAX_EPOCH = 4_102_444_800.0


def judged_upload_id(value: Any) -> Optional[str]:
    if isinstance(value, str) and _ID_RE.match(value):
        return value
    return None


def _text(value: Any, limit: int, *, allow_empty: bool = False
          ) -> Optional[str]:
    if not isinstance(value, str) or len(value) > limit:
        return None
    if not allow_empty and not value:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def _epoch(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    parsed = float(value)
    if not math.isfinite(parsed) or not 0 <= parsed <= _MAX_EPOCH:
        return None
    return parsed


def judged_metadata_key(value: Any) -> Optional[str]:
    """Metadata keys are printable ASCII tokens, never controls."""
    if not isinstance(value, str) or not value \
            or len(value) > MAX_METADATA_KEY:
        return None
    if any(not 0x21 <= ord(c) <= 0x7E or c == "," for c in value):
        return None
    return value


def judged_metadata_value(value: Any) -> Optional[str]:
    """Decoded metadata values carry no control characters.

    A NUL/newline filename or path must be refused at the protocol
    edge, not ride into routing and filesystem calls.
    """
    if not isinstance(value, str) or len(value) > MAX_METADATA_VALUE:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def judged_part_offset(size: Any, length: Any) -> Optional[int]:
    """A .part size is a true offset only within the declared length."""
    if isinstance(size, bool) or not isinstance(size, int):
        return None
    if isinstance(length, bool) or not isinstance(length, int):
        return None
    if not 0 <= size <= length:
        return None
    return size


def judged_tus_record(record: Any, upload_id: Any,
                      max_length: int, *, now: Any = None,
                      max_ttl: Any = None) -> Optional[Dict[str, Any]]:
    """Judge an on-disk tus session record; garbage reads None."""
    judged_id = judged_upload_id(upload_id)
    if judged_id is None or not isinstance(record, dict):
        return None
    if record.get("id") != judged_id:
        return None
    principal = _text(record.get("principal"), 256)
    filename = _text(record.get("filename"), 255)
    path = _text(record.get("path", ""), 2048, allow_empty=True)
    logical = _text(record.get("logical_path", ""), 4096,
                    allow_empty=True)
    account_raw = record.get("account")
    account = None if account_raw is None else _text(account_raw, 256)
    if principal is None or filename is None or path is None \
            or logical is None \
            or (account_raw is not None and account is None):
        return None
    length = record.get("length")
    if isinstance(length, bool) or not isinstance(length, int) \
            or not 0 <= length <= max_length:
        return None
    created = _epoch(record.get("created_at"))
    expires = _epoch(record.get("expires_at"))
    if created is None or expires is None:
        return None
    # tus-check: a tampered expires_at at the 2100 cap never expired
    # and pinned its .part forever. When the caller supplies now and
    # the session TTL, expiry may lead now by at most TTL + skew
    # (sliding refresh rewrites expires_at, so this never rejects a
    # live session) and creation may not sit in the future.
    if isinstance(now, (int, float)) and not isinstance(now, bool) \
            and math.isfinite(float(now)):
        if created > float(now) + MAX_CLOCK_SKEW:
            return None
        if isinstance(max_ttl, (int, float)) \
                and not isinstance(max_ttl, bool) \
                and math.isfinite(float(max_ttl)) and float(max_ttl) > 0 \
                and expires > float(now) + float(max_ttl) + MAX_CLOCK_SKEW:
            return None
    return {
        "id": judged_id,
        "principal": principal,
        "account": account,
        "path": path,
        "filename": filename,
        "logical_path": logical,
        "length": length,
        "created_at": created,
        "expires_at": expires,
    }
