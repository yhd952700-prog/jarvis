"""httpx 同步客户端工厂唯一权威（backend-five14 分片 C）。

此前 google_drive / google_workspace 各写一份逐字相同的
``_client(transport)``（timeout=20.0，transport 供测试注入假
上游）。本函数是唯一实现，两模块以 ``_client = httpx_client``
别名保留历史名。httpx 延迟导入，冷导入不付费。
"""

from __future__ import annotations

from typing import Any, Dict

__all__ = ["httpx_client"]


def httpx_client(transport: Any = None, *, timeout: float = 20.0):
    import httpx

    kwargs: Dict[str, Any] = {"timeout": timeout}
    if transport is not None:
        kwargs["transport"] = transport
    return httpx.Client(**kwargs)
