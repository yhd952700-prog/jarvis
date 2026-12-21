"""大小写不敏感多值 HTTP 头唯一权威单出口（委托 multidict CIMultiDict）。

全球扩展第二十五批分片 A 真替换：此前两处手写 lower-dict——
``src.gateway.view_as`` ASGI scope 头
``{k.decode().lower(): v.decode() for k, v in scope["headers"]}`` 与
``src.observability.api_usage.caller_class``
``{str(k).lower(): str(v) for k, v in dict(headers).items()}``。
探针实测旧缺陷：重复 ``X-Jarvis-View-As`` / ``Authorization`` /
``X-Jarvis-Client`` 静默后写胜出（视角目标/令牌/调用方类别可被
第二头改判）；畸形头对（str 对、元数不对）裸
AttributeError/ValueError 逃逸中间件成 500；CRLF 注入值、空名、
空格名照收；非字符串值 str() 强转冒充合法头。

现大小写不敏感与多值存储委托 multidict（Apache-2.0，锁 7.2.1，
requirements/uv.lock 在册，此前 aiohttp/yarl 链传递依赖 used:no）
``CIMultiDict`` 为唯一权威，本模块只做产品契约外壳 fail-closed：

- 头名须 RFC 9110 token、头值禁 CTL（HTAB 除外），畸形一律
  :class:`HttpHeadersError`，绝不裸异常逃逸、绝不强转冒充。
- ``get`` 只认单值：同名多值且互不相同即冲突报错（安全头重复
  冲突 fail-closed，不后写胜出也不先写胜出）；同值重复（代理
  常见）折叠为一。未被 ``get`` 访问的多值头（cookie 等）合法
  保留，``get_all`` 可取全量。
- ASGI scope 头须 (bytes, bytes) 对序列；映射/对序列面键值须
  str。multidict 延迟导入保冷启动；缺失直接 ``ImportError``，
  绝不回落手写 lower-dict（回落即第二权威）。

不入本出口的同形面（语义不同，维持登记）：starlette
Headers/MutableHeaders 既有框架面、响应头拼装、integrations
出站头脱敏日志（只读展示，非解析权威）。
"""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping, Optional, Tuple

__all__ = [
    "HttpHeaders",
    "HttpHeadersError",
    "headers_from_asgi_scope",
    "headers_from_mapping_or_pairs",
]

#: RFC 9110 token（头名字符集）。
_TOKEN_RE = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
#: 头值禁 CTL（HTAB \x09 除外）与 DEL。
_CTL_RE = re.compile(r"[\x00-\x08\x0a-\x1f\x7f]")


class HttpHeadersError(ValueError):
    """HTTP 头契约非法或同名多值冲突（fail-closed）。"""


def _validate(name: Any, value: Any) -> Tuple[str, str]:
    if not isinstance(name, str) or not _TOKEN_RE.match(name):
        raise HttpHeadersError(f"非法头名：{name!r}")
    if not isinstance(value, str) or _CTL_RE.search(value):
        raise HttpHeadersError(f"非法头值（{name}）")
    return name, value


class HttpHeaders:
    """大小写不敏感多值头只读视图（存储委托 multidict CIMultiDict）。"""

    __slots__ = ("_data",)

    def __init__(self, pairs: Iterable[Tuple[str, str]]) -> None:
        from multidict import CIMultiDict

        self._data = CIMultiDict(_validate(k, v) for k, v in pairs)

    def get(self, name: str, default: Optional[str] = None) -> Optional[str]:
        """取单值头：缺失回 default；同名多值冲突报错，同值折叠。"""
        values = self._data.getall(name, [])
        if not values:
            return default
        if len(set(values)) > 1:
            raise HttpHeadersError(f"头 {name} 多值冲突，拒绝猜测")
        return values[0]

    def get_all(self, name: str) -> Tuple[str, ...]:
        return tuple(self._data.getall(name, []))

    def __contains__(self, name: str) -> bool:
        return name in self._data

    def __len__(self) -> int:
        return len(self._data)


def headers_from_asgi_scope(scope_headers: Any) -> HttpHeaders:
    """ASGI scope ``headers``（(bytes, bytes) 对序列）→ HttpHeaders。

    None/空序列为空头集；其余畸形（非对、非 bytes、元数不对、
    非 token 名、CTL 值）一律 HttpHeadersError。
    """
    if scope_headers is None:
        return HttpHeaders(())
    if isinstance(scope_headers, (str, bytes, Mapping)):
        raise HttpHeadersError("ASGI scope 头须 (bytes, bytes) 对序列")
    pairs = []
    try:
        iterator = iter(scope_headers)
    except TypeError:
        raise HttpHeadersError("ASGI scope 头不可迭代") from None
    for pair in iterator:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise HttpHeadersError(f"ASGI scope 头对畸形：{pair!r}")
        raw_name, raw_value = pair
        if not isinstance(raw_name, (bytes, bytearray)) or not isinstance(
            raw_value, (bytes, bytearray)
        ):
            raise HttpHeadersError("ASGI scope 头名/值须 bytes")
        pairs.append(
            (bytes(raw_name).decode("latin-1"),
             bytes(raw_value).decode("latin-1"))
        )
    return HttpHeaders(pairs)


def headers_from_mapping_or_pairs(headers: Any) -> HttpHeaders:
    """映射或 (str, str) 对序列 → HttpHeaders；None 为空头集。

    键值非 str 一律 HttpHeadersError（旧面 str() 强转冒充合法头）。
    """
    if headers is None:
        return HttpHeaders(())
    if isinstance(headers, Mapping) or hasattr(headers, "items"):
        return HttpHeaders(list(headers.items()))
    if isinstance(headers, (str, bytes)):
        raise HttpHeadersError("头须映射或 (str, str) 对序列")
    pairs = []
    try:
        iterator = iter(headers)
    except TypeError:
        raise HttpHeadersError("头不可迭代") from None
    for pair in iterator:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise HttpHeadersError(f"头对畸形：{pair!r}")
        pairs.append((pair[0], pair[1]))
    return HttpHeaders(pairs)
