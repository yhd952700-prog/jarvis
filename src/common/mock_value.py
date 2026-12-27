"""Mock shape judgement sole authority (mock-check 20261226).

Simulation-check judged the simulated risk provider; the remaining
mock surfaces still read shapes raw: MockProvider returned a garbage
``notice`` verbatim (dict/secret leak, non-str crash downstream),
MockAdapter echoed the user's prompt as a fabricated unlabelled
answer and accepted garbage message shapes, and ``is_mock="false"``
bool-read as mock (real provider mislabelled, legacy text in the
INTEGER column likewise).  This module only judges shapes,
fail-closed: only true True / stored 1 is mock.
"""
from __future__ import annotations

from typing import Any, List, Optional

MAX_NOTICE = 2000
MAX_MESSAGES = 256
ROLES = frozenset({"system", "user", "assistant", "tool"})

MOCK_NOT_CONFIGURED_CONTENT = (
    "[模拟] 还没有配置真实模型，这不是真实回答。"
    "请先连接模型后再发送。")
MOCK_STREAM_CONTENT = "[模拟] 还没有配置真实模型，这不是真实回答。"


def notice_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_NOTICE:
        return None
    return text


def is_mock_flag(value: Any) -> bool:
    """Only true True is mock; "false"/1/garbage never mislabel."""
    return value is True


def stored_is_mock(value: Any) -> bool:
    """Stored column: only integer 1 (not True-text/"false") is mock."""
    return type(value) is int and value == 1


def messages_or_none(value: Any) -> Optional[List[dict]]:
    if not isinstance(value, (list, tuple)) or not value:
        return None
    if len(value) > MAX_MESSAGES:
        return None
    rows = []
    for row in value:
        if not isinstance(row, dict):
            return None
        if row.get("role") not in ROLES:
            return None
        if not isinstance(row.get("content"), str):
            return None
        rows.append({"role": row["role"], "content": row["content"]})
    return rows
