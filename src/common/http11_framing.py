"""HTTP/1.1 帧唯一权威（h11，全球扩展第二十一批分片 B）。

旧面在 dual-engine sidecar 客户端手拼请求行/头、手拆响应
（find CRLFCRLF 切头、partition(":") 拆头行、dict 后写覆盖先写）。
手写解析器不做合法性判定：垃圾状态行照收（版本 token 从不校验）、
无冒号的头行静默丢弃、冒号前空格照收、重复签名头后写胜出、
Content-Length 与 Transfer-Encoding 并存照收、body 后尾随字节
直接忽略——帧层 fail-open，全靠下游签名校验偶然拦截。

本模块是全仓唯一的「HTTP/1.1 请求序列化 / 响应帧解析」出口：

1. 状态机归 h11（MIT，已在锁 0.16.0，此前仅 httpcore/uvicorn
   传递依赖、src 零 import）：请求序列化、响应状态行/头行合法性、
   Content-Length 冲突、chunked 帧、EOF 完整性都由库判定。
   h11 缺失直接 ImportError，绝不回落手写解析（回落即第二权威）。
2. 外壳只留产品契约（sidecar 一连接一请求一响应）：
   只认 HTTP/1.1、最终状态 200-599（1xx 信息响应不是答案）、
   只认 Content-Length 定帧（Transfer-Encoding 一律拒绝，含
   CL+TE 并存的走私形状；无 CL 的 close 定帧同样拒绝——旧契约
   本就要求 CL，Node sidecar 恒发 CL）、重复头名一律拒绝
   （h11 已把同值重复 CL 归一为一条、异值 CL 直接报错）、
   头值控制字节拒绝、头块/响应体双上限、响应后尾随字节拒绝。
3. 错误只分三类机读 ``kind``：invalid（帧/契约非法）、
   too_large（头块或响应体超限）、incomplete（EOF 前未收满）。
   调用方按 kind 映射自己的错误码与文案，本模块不猜策略。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

#: 头块上限默认值，与旧手写解析器的 64KiB 头上限一致。
DEFAULT_MAX_HEADER_BYTES = 65536

_TOKEN_RE = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_DECIMAL_RE = re.compile(r"^[0-9]+$")


class Http11FramingError(ValueError):
    """HTTP/1.1 帧非法（fail-closed）。``kind`` 为机读分类。"""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message


@dataclass(frozen=True)
class Http11Response:
    status: int
    headers: dict[str, str]
    body: bytes


def _invalid(message: str) -> Http11FramingError:
    return Http11FramingError("invalid", message)


def _check_header_value(value: str) -> None:
    for ch in value:
        code = ord(ch)
        if code == 0x09:  # HTAB 合法
            continue
        if code < 0x20 or code == 0x7F:
            raise _invalid("header value contains control characters")
        if code > 0xFF:
            raise _invalid("header value is not latin-1 encodable")


class Http11Exchange:
    """一次 HTTP/1.1 请求/响应交换（一连接一请求一响应）。

    构造即完成请求序列化（``request_bytes`` 可直接 sendall）；
    响应字节经 ``feed`` 增量喂入，收满返回 ``Http11Response``，
    未收满返回 None；对端关连接时调 ``feed_eof`` 做完整性判定。
    """

    def __init__(
        self,
        method: str,
        target: str,
        headers: Sequence[Tuple[str, str]],
        body: bytes,
        *,
        max_body_bytes: int,
        max_header_bytes: int = DEFAULT_MAX_HEADER_BYTES,
    ) -> None:
        if max_body_bytes < 0 or max_header_bytes <= 0:
            raise ValueError("size limits must be positive")
        self._max_body_bytes = max_body_bytes
        self._conn, self.request_bytes = self._serialize(
            method, target, headers, body, max_header_bytes
        )
        self._status: Optional[int] = None
        self._headers: dict[str, str] = {}
        self._content_length: Optional[int] = None
        self._body = bytearray()
        self._done = False

    # ------------------------------------------------------------ request

    @staticmethod
    def _serialize(method, target, headers, body, max_header_bytes):
        if not _TOKEN_RE.match(method or ""):
            raise _invalid(f"invalid HTTP method {method!r}")
        if (
            not target
            or any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in target)
            or not target.isascii()
        ):
            raise _invalid(f"invalid request target {target!r}")
        if not isinstance(body, (bytes, bytearray)):
            raise _invalid("request body must be bytes")
        seen: dict[str, str] = {}
        wire_headers: list[tuple[bytes, bytes]] = []
        for name, value in headers:
            if not _TOKEN_RE.match(name or ""):
                raise _invalid(f"invalid header name {name!r}")
            if not isinstance(value, str):
                raise _invalid(f"header {name!r} value must be str")
            _check_header_value(value)
            lowered = name.lower()
            if lowered in seen:
                raise _invalid(f"duplicate header {name!r}")
            seen[lowered] = value
            wire_headers.append(
                (name.encode("ascii"), value.encode("latin-1"))
            )
        if "transfer-encoding" in seen:
            raise _invalid("Transfer-Encoding is not part of the contract")
        raw_length = seen.get("content-length")
        if raw_length is None or not _DECIMAL_RE.match(raw_length.strip()):
            raise _invalid("request has no valid Content-Length")
        if int(raw_length) != len(body):
            raise _invalid("Content-Length does not match request body")

        import h11  # 延迟导入保冷启动；缺失即 ImportError，不回落

        conn = h11.Connection(
            h11.CLIENT, max_incomplete_event_size=max_header_bytes
        )
        try:
            head = conn.send(
                h11.Request(
                    method=method.encode("ascii"),
                    target=target.encode("ascii"),
                    headers=wire_headers,
                )
            )
            data = conn.send(h11.Data(data=bytes(body))) if body else b""
            tail = conn.send(h11.EndOfMessage())
        except h11.LocalProtocolError as exc:
            raise _invalid(f"cannot serialize request: {exc}") from None
        return conn, (head or b"") + (data or b"") + (tail or b"")

    # ----------------------------------------------------------- response

    def feed(self, chunk: bytes) -> Optional[Http11Response]:
        """喂入响应字节；收满返回响应，未收满返回 None。"""
        if self._done:
            raise _invalid("response already complete")
        if chunk:
            self._conn.receive_data(bytes(chunk))
        return self._pump(eof=False)

    def feed_eof(self) -> Http11Response:
        """对端已关连接：收满返回响应，否则 incomplete。"""
        if self._done:
            raise _invalid("response already complete")
        self._conn.receive_data(b"")
        result = self._pump(eof=True)
        if result is None:  # pragma: no cover - _pump(eof) 必抛或返回
            raise Http11FramingError(
                "incomplete", "connection closed without a full response"
            )
        return result

    def _pump(self, *, eof: bool) -> Optional[Http11Response]:
        import h11

        while True:
            try:
                event = self._conn.next_event()
            except h11.RemoteProtocolError as exc:
                text = str(exc)
                if "too long" in text:
                    raise Http11FramingError(
                        "too_large", "response headers too large"
                    ) from None
                if eof or "peer closed" in text:
                    raise Http11FramingError(
                        "incomplete",
                        "connection closed without a full response",
                    ) from None
                raise _invalid(f"malformed HTTP response: {text}") from None
            if event is h11.NEED_DATA:
                if eof:
                    raise Http11FramingError(
                        "incomplete",
                        "connection closed without a full response",
                    )
                return None
            if event is h11.PAUSED:
                raise _invalid("trailing data after response")
            if isinstance(event, h11.InformationalResponse):
                raise _invalid(
                    f"informational response {event.status_code} "
                    "is not a final answer"
                )
            if isinstance(event, h11.Response):
                self._on_response(event)
                continue
            if isinstance(event, h11.Data):
                self._body.extend(event.data)
                if len(self._body) > self._max_body_bytes:
                    raise Http11FramingError(
                        "too_large", "response body exceeds size limit"
                    )
                continue
            if isinstance(event, h11.EndOfMessage):
                return self._finish(event)
            raise _invalid(f"unexpected HTTP event {event!r}")

    def _on_response(self, event) -> None:
        if self._status is not None:
            raise _invalid("second response on one connection")
        if event.http_version != b"1.1":
            raise _invalid(
                f"unsupported HTTP version {event.http_version!r}"
            )
        if not 200 <= event.status_code <= 599:
            raise _invalid(f"invalid response status {event.status_code}")
        headers: dict[str, str] = {}
        for raw_name, raw_value in event.headers:
            name = raw_name.decode("latin-1").lower()
            value = raw_value.decode("latin-1").strip(" \t")
            _check_header_value(value)
            if name in headers:
                raise _invalid(f"duplicate response header {name!r}")
            headers[name] = value
        if "transfer-encoding" in headers:
            raise _invalid("Transfer-Encoding is not part of the contract")
        raw_length = headers.get("content-length")
        if raw_length is None or not _DECIMAL_RE.match(raw_length):
            raise _invalid("response has no valid Content-Length")
        content_length = int(raw_length)
        if content_length > self._max_body_bytes:
            raise Http11FramingError(
                "too_large", "response body exceeds size limit"
            )
        self._status = event.status_code
        self._headers = headers
        self._content_length = content_length

    def _finish(self, event) -> Http11Response:
        if self._status is None or self._content_length is None:
            raise _invalid("response ended before headers")
        if event.headers:
            raise _invalid("trailing headers are not part of the contract")
        trailing, _ = self._conn.trailing_data
        if trailing:
            raise _invalid("trailing data after response")
        if len(self._body) != self._content_length:
            raise _invalid(
                "response body length does not match Content-Length"
            )
        self._done = True
        return Http11Response(
            status=self._status,
            headers=dict(self._headers),
            body=bytes(self._body),
        )
