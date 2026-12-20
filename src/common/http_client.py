"""httpx 同步客户端唯一出口（backend-five14 分片 C 建，global28 B16 扩面）。

此前 google_drive / google_workspace 各写一份逐字相同的
``_client(transport)``（timeout=20.0，transport 供测试注入假
上游）。本模块是唯一实现，两模块以 ``_client = httpx_client``
别名保留历史名。

global28 B16 把 pipelines APISource/APISink、observability
WebhookSink、distribution etcd 适配器四处 ``requests`` 生产调用
收敛到这里：一次性请求走 :func:`http_request`，长连接池
（etcd）走 :func:`httpx_client`。等价口径：旧 ``requests``
默认跟随重定向，httpx 默认不跟——迁移面显式
``follow_redirects=True``；``httpx_client`` 本身默认仍为
``False``，google 两模块行为不变。httpx 延迟导入，冷导入不付费。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

__all__ = ["httpx_client", "http_request"]


def httpx_client(
    transport: Any = None,
    *,
    timeout: float = 20.0,
    follow_redirects: bool = False,
):
    import httpx

    kwargs: Dict[str, Any] = {
        "timeout": timeout,
        "follow_redirects": follow_redirects,
    }
    if transport is not None:
        kwargs["transport"] = transport
    try:
        return httpx.Client(**kwargs)
    except httpx.InvalidURL:
        # 环境代理变量畸形（如 NO_PROXY 含 [::1]，requests/urllib 可容忍、
        # httpx 建代理挂载即抛 InvalidURL）与目标服务无关；按
        # mcp_adapter 先例改直连再试，调用方仍按原口径 fail-closed。
        # 不记录环境变量值（可能含代理凭据）。
        logger.warning(
            "httpx env proxy config unparsable; falling back to direct client"
        )
        return httpx.Client(trust_env=False, **kwargs)


def http_request(
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, Any]] = None,
    json: Any = None,
    timeout: float = 20.0,
    transport: Any = None,
):
    """一次性同步 HTTP 请求（旧 ``requests.request`` 的等价单出口）。

    跟随重定向（requests 默认）；``params``/``json`` 为 ``None``
    时不发送对应部分，与 requests 一致。状态码不自动抛错，
    调用方按原口径 ``raise_for_status()`` 或查 ``status_code``；
    传输失败原样抛出，由调用方 fail-closed 翻译。
    """
    kwargs: Dict[str, Any] = {}
    if headers:
        kwargs["headers"] = headers
    if params is not None:
        kwargs["params"] = params
    if json is not None:
        kwargs["json"] = json
    with httpx_client(
        transport, timeout=timeout, follow_redirects=True
    ) as client:
        return client.request(method, url, **kwargs)
