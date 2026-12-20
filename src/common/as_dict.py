"""dataclass ``as_dict`` 唯一权威（backend-five20 分片 B）。

三处 dataclass 此前各写一份逐字相同的
``def as_dict(self): return asdict(self)``。序列化判定只此
一份（stdlib dataclasses.asdict 深拷贝语义不变）。
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

__all__ = ["AsDictMixin"]


class AsDictMixin:
    """dataclass 子类：``as_dict()`` 即 ``dataclasses.asdict(self)``。"""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)  # type: ignore[arg-type]
