"""intel 只读 HTTP 客户端生命周期唯一权威（backend-five18 分片 B）。

GitHubClient 与 OsvClient 此前各写一份相同的 httpx 客户端创建
（transport 注入 / allow_network 开关 / follow_redirects）、
network_enabled、budget、close。httpx 为成熟库（BSD-3），本基类
只收生命周期判定，不造 HTTP 核心：默认不联网（allow_network=False
且无 transport 时无客户端，查询 fail-closed 报 network_disabled），
注入的 transport 供测试假上游。
"""
from __future__ import annotations

from typing import Any, Optional

import httpx

from .models import ScanBudget

__all__ = ["BudgetedHttpClient"]


class BudgetedHttpClient:
    """带扫描预算的只读 httpx 客户端基类。"""

    def __init__(
        self,
        *,
        transport: Optional[httpx.BaseTransport] = None,
        allow_network: bool = False,
        budget: Optional[ScanBudget] = None,
        base_url: str,
        timeout: float = 15.0,
    ) -> None:
        self._base_url = base_url
        self._budget = budget
        self._client: Optional[httpx.Client] = None
        if transport is not None:
            self._client = httpx.Client(
                transport=transport, timeout=timeout, follow_redirects=True
            )
        elif allow_network:
            self._client = httpx.Client(timeout=timeout, follow_redirects=True)

    @property
    def network_enabled(self) -> bool:
        return self._client is not None

    @property
    def budget(self) -> Optional[ScanBudget]:
        return self._budget

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> Any:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()
