"""上下文管理器关闭唯一权威（backend-five20 分片 B）。

六处持 ``close()`` 的类此前各写一份逐字相同的
``__enter__``（return self）/``__exit__``（self.close()）。
本 mixin 是唯一实现；各类的 close 语义（sqlite 连接、httpx
客户端、vault 租约、指标仓）仍归各自，不在此合并。
"""

from __future__ import annotations

from typing import Any

__all__ = ["CloseContextMixin"]


class CloseContextMixin:
    """``with obj:`` 进入返回自身，退出调用自身 ``close()``。"""

    def close(self) -> None:  # pragma: no cover - 子类实现
        raise NotImplementedError

    def __enter__(self) -> Any:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()
