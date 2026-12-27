"""便携核查判定唯一权威（portable-check 20261226）。

个人数据导出残留面（data_portability 采集/Markdown/CSV/组包 +
凭据哨兵）：垃圾行绝不崩 AttributeError、裸串绝不逐字拆、
容器绝不 repr 骑行进导出包、NaN 绝不写成非法 JSON、
``include_files="false"`` 绝不真值读带上文件、Bot 嵌套凭据
绝不只剥顶层、分页 total 垃圾绝不 int() 崩整包、哨兵不可
扫描内容绝不崩而是 fail-closed 命中。通用判定委托
export_value/import_value/upgrade_value，不另立副本。
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from src.common.export_value import clean_export_value, judged_export_count
from src.common.import_value import judged_tags

__all__ = [
    "clean_bot_config",
    "judged_chunk_texts",
    "judged_epoch_iso",
    "judged_labels",
    "judged_mapping_or_empty",
    "judged_page",
    "judged_rows_or_empty",
    "judged_scan_bytes",
    "judged_scan_texts",
    "looks_like_credential_name",
    "text_or_empty",
]

_EPOCH_CAP = 253402300799  # 9999-12-31

_CREDENTIAL_HINTS = (
    ".env", "auth_secrets", "recovery_code", "recovery_handoff",
    "model_config_key", "id_rsa", "id_ed25519", ".pem", ".pfx", ".p12",
    ".key", ".kdbx", "credential", "credentials", "password", "passwd",
    "secret", "token", "api_key", "apikey", "api-key", "cookie",
    "session", "private_key", "auth_token", "access_key",
)


def text_or_empty(value: Any) -> str:
    return value if isinstance(value, str) else ""


def judged_epoch_iso(value: Any) -> str:
    """epoch 秒判定：bool/容器/非有限/超范围读空绝不崩。"""
    if isinstance(value, bool):
        return ""
    if isinstance(value, str):
        try:
            value = float(value.strip())
        except ValueError:
            return ""
    if not isinstance(value, (int, float)):
        return ""
    stamp = float(value)
    if not math.isfinite(stamp) or stamp <= 0 or stamp > _EPOCH_CAP:
        return ""
    return datetime.fromtimestamp(
        stamp, timezone.utc).replace(tzinfo=None).isoformat()


def judged_rows_or_empty(value: Any) -> List[Dict[str, Any]]:
    """读面行表：list/tuple 的 dict 行才收，裸串/垃圾行跳过不崩。"""
    if not isinstance(value, (list, tuple)):
        return []
    return [row for row in value if isinstance(row, dict)]


def judged_mapping_or_empty(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def judged_labels(value: Any) -> List[str]:
    """标签/能力列表：裸串是一个标签，容器条目丢弃。"""
    if isinstance(value, str):
        return [value] if value.strip() else []
    return judged_tags(value)


def judged_page(page: Any) -> Tuple[List[Dict[str, Any]], int]:
    """分页读面：page/rows/total 垃圾判定，total 坏读行数。"""
    mapping = judged_mapping_or_empty(page)
    rows = judged_rows_or_empty(mapping.get("documents"))
    total = judged_export_count(mapping.get("total"))
    return rows, max(total, len(rows))


def judged_chunk_texts(chunks: Any) -> List[str]:
    """chunk 文本：只认 dict 行的文本字段，裸串绝不逐字拆。"""
    return [
        text for text in (
            text_or_empty(row.get("text"))
            for row in judged_rows_or_empty(chunks))
        if text.strip()
    ]


def _bot_secret_key(key: Any) -> bool:
    if not isinstance(key, str):
        return True
    lowered = key.strip().lower().replace("-", "_")
    return any(
        marker in lowered
        for marker in ("token", "secret", "password", "passwd", "api_key",
                       "apikey", "credential", "authorization", "cookie",
                       "session", "private_key")
    ) or lowered in ("avatar", "avatar_data", "last_message")


def clean_bot_config(bot: Dict[str, Any]) -> Dict[str, Any]:
    """Bot 配置递归剥凭据键（含嵌套），非文本键丢弃，
    monkey/keyboard 等含 key 子串的正常键保留。"""
    def clean(value: Any, depth: int = 0) -> Any:
        if depth > 8:
            return None
        if isinstance(value, dict):
            return {
                k: clean(v, depth + 1)
                for k, v in value.items() if not _bot_secret_key(k)
            }
        if isinstance(value, (list, tuple)):
            return [clean(v, depth + 1) for v in value[:10000]]
        return clean_export_value(value)

    return clean(bot)


def looks_like_credential_name(name: Any) -> bool:
    """按文件名识别凭据：credentials/token/password/secret 等
    常见凭据文件名一律跳过，容器名读非凭据不崩。"""
    lowered = text_or_empty(name).lower()
    if not lowered:
        return False
    if lowered.startswith(".env") or lowered.endswith(".env"):
        return True
    return any(hint in lowered for hint in _CREDENTIAL_HINTS)


def judged_scan_bytes(data: Any) -> bytes:
    """哨兵扫描输入：bytes/bytearray/memoryview/str 才可扫描；
    其余垃圾返回 None 由调用方 fail-closed 命中，绝不崩。"""
    if isinstance(data, str):
        return data.encode("utf-8", "replace")
    if isinstance(data, (bytes, bytearray, memoryview)):
        return bytes(data)
    return None  # type: ignore[return-value]


_ESCAPE_RE = re.compile(r"\\(?:u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2}))")
_INVISIBLE = dict.fromkeys(
    [0x00, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF], None)


def judged_scan_texts(data: Any) -> List[str]:
    """哨兵扫描视图：原文 + 去不可见字符 + 转义解码，防编码绕过。

    UTF-16/32 文本的 ASCII 凭据夹着 NUL、零宽字符插进 Key、
    JSON ``\\uXXXX``/``\\xXX`` 转义拼出 Key，原文视图都看不见；
    逐视图扫描才不漏。不可扫描垃圾返回空表，由调用方
    fail-closed 命中，绝不崩、绝不放行。
    """
    judged = judged_scan_bytes(data)
    if judged is None:
        return []
    raw = judged.decode("latin-1")
    views = [raw]
    # UTF-8 视图：零宽字符的 UTF-8 字节序在 latin-1 视图里不是
    # U+200B 本身，须先按 UTF-8 解码再去不可见字符。
    utf8 = judged.decode("utf-8", "ignore").translate(_INVISIBLE)
    if utf8 and utf8 not in views:
        views.append(utf8)
    stripped = raw.translate(_INVISIBLE)
    if stripped != raw and stripped not in views:
        views.append(stripped)
    for view in list(views):
        if "\\" in view:
            decoded = _ESCAPE_RE.sub(
                lambda m: chr(int(m.group(1) or m.group(2), 16)), view)
            if decoded not in views:
                views.append(decoded)
    return views
