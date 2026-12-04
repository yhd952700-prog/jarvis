"""X 实时只读接入（能力阶段，宪章决定 ④ 第六项）。

公开能力只有读：关键词搜近期帖子、指定账号时间线。发帖/转推/
关注一律不在本包范围，也没有对应的接口。

唯一真相源：``src/x/client.py``（X API v2 客户端）、
``src/ai/tools/x_tools.py``（两件 Bot 工具）、``docs/X.md``。
"""

from src.x.client import (
    POST_READ_PRICE_USD,
    USER_READ_PRICE_USD,
    XApiError,
    XClient,
    XNotConfiguredError,
    XPost,
    XRateLimitedError,
    XSearchResult,
)

__all__ = [
    "POST_READ_PRICE_USD",
    "USER_READ_PRICE_USD",
    "XApiError",
    "XClient",
    "XNotConfiguredError",
    "XPost",
    "XRateLimitedError",
    "XSearchResult",
]
