"""Bot 可调用的 X 实时工具：未提供（Phase 4 stubs 线）。

X 实时搜索须走 X 官方 API（pay-per-use，无免费层），开户/充值须 Hughes
裁定，本线不替他决定。因此两件工具**未提供**：调用一律回
``success False`` + status ``not_available`` + 原因，不发请求、不花钱、
不编数据、不静默返回空列表。

X API v2 只读客户端本身（``src/x/client.py``）仍在仓内，是未暴露的库
代码：无工具注册、无分档、无文档入口；待 Hughes 裁定开户/充值后，
由另线接线（注册 + 成本上限）再启用。接法与费用见 docs/X.md。
"""

from __future__ import annotations
from src.ai.tools.base import tool_fail as _fail

from typing import Any, Dict

_NOT_AVAILABLE = (
    "X 实时搜索未提供：须走 X 官方 API（pay-per-use，无免费层），"
    "开户/充值待 Hughes 裁定，本线不替他决定；接通方案与费用见 docs/X.md。"
)



def _not_available() -> Dict[str, Any]:
    """未提供回执唯一判定（backend-five25）：两工具此前逐字复制。"""
    return _fail("not_available", _NOT_AVAILABLE)


def x_search_recent(
    query: str = "",
    max_results: int = 10,
    **kwargs: Any,
) -> Dict[str, Any]:
    """关键词搜近期帖子：未提供（not_available + 原因），不发请求。"""
    return _not_available()


def x_user_timeline(
    username: str = "",
    max_results: int = 10,
    **kwargs: Any,
) -> Dict[str, Any]:
    """指定账号时间线：未提供（not_available + 原因），不发请求。"""
    return _not_available()
