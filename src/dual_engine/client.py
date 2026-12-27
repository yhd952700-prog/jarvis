"""Synchronous client for the dual-engine Node sidecar.

The client speaks HTTP/1.1 over a raw socket to a literal loopback
address only.  A raw socket (instead of a pooled HTTP client) keeps the
semantics exact for this foundation layer: one connection per call, a
hard deadline, and true cancellation by closing the socket, which the
sidecar observes as an aborted request.  Every response signature and
result schema is verified before the result reaches callers.
"""

from __future__ import annotations

import select
import socket
import threading
import time
from typing import Any

from src.common.dual_engine_value import (
    clean_loopback_host,
    clean_port,
    clean_timeout_s,
    clean_token,
)
from src.common.http11_framing import Http11Exchange, Http11FramingError

from .protocol import (
    MAX_BODY_BYTES,
    RPC_PATH,
    SIGNATURE_HEADER,
    ErrorCode,
    SidecarError,
    build_request,
    parse_response,
)


class SidecarTimeout(SidecarError):
    def __init__(self, message: str = "sidecar request timed out") -> None:
        super().__init__(ErrorCode.REQUEST_TIMEOUT, message, retryable=True)


class SidecarCancelled(SidecarError):
    def __init__(self, message: str = "sidecar request cancelled") -> None:
        super().__init__(ErrorCode.REQUEST_CANCELLED, message, retryable=False)


class SidecarUnavailable(SidecarError):
    def __init__(self, message: str) -> None:
        super().__init__(
            ErrorCode.SIDECAR_UNAVAILABLE, message, retryable=True
        )


class SidecarClient:
    """One sidecar endpoint (loopback host, port, per-process token)."""

    def __init__(
        self,
        host: str,
        port: int,
        token: str,
        *,
        default_timeout_s: float = 5.0,
    ) -> None:
        # 形状判定（dual-engine-check）：int host/bool port/bytes
        # token/天文超时不读合法，错误不回吐垃圾值。
        judged_host = clean_loopback_host(host)
        if judged_host is None:
            raise SidecarError(
                ErrorCode.NETWORK_NON_LOOPBACK,
                "sidecar host must be a literal loopback IP",
            )
        judged_port = clean_port(port)
        if judged_port is None:
            raise ValueError("invalid sidecar port")
        judged_token = clean_token(token)
        if judged_token is None:
            raise SidecarError(
                ErrorCode.AUTH_TOKEN_MISSING,
                "sidecar token must be at least 32 characters",
            )
        judged_timeout = clean_timeout_s(default_timeout_s)
        if judged_timeout is None:
            raise ValueError(
                "default_timeout_s must be positive and finite")
        self._host = judged_host
        self._port = judged_port
        self._token = judged_token
        self._default_timeout_s = judged_timeout

    @property
    def host(self) -> str:
        return self._host

    @property
    def port(self) -> int:
        return self._port

    def __repr__(self) -> str:  # token deliberately excluded
        return f"SidecarClient(host={self._host!r}, port={self._port!r})"

    def call(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        timeout_s: float | None = None,
        cancel_event: threading.Event | None = None,
        space_id: str | None = None,
    ) -> dict[str, Any]:
        """Call one RPC method with deadline and cooperative cancellation."""
        raw_timeout = (
            self._default_timeout_s if timeout_s is None else timeout_s)
        timeout = clean_timeout_s(raw_timeout)
        if timeout is None:
            # NaN passed ``<= 0`` and leaked a raw socket
            # ValueError; inf hung past the hard deadline.
            raise ValueError(
                "timeout_s must be positive and finite")
        if cancel_event is not None and not callable(
                getattr(cancel_event, "is_set", None)):
            raise ValueError("cancel_event must be a threading.Event")
        deadline = time.monotonic() + timeout
        signed = build_request(method, params, self._token, space_id=space_id)

        def remaining() -> float:
            if cancel_event is not None and cancel_event.is_set():
                raise SidecarCancelled()
            left = deadline - time.monotonic()
            if left <= 0:
                raise SidecarTimeout(
                    f"sidecar method {method!r} exceeded {timeout:.3f}s"
                )
            return left

        family = socket.AF_INET6 if ":" in self._host else socket.AF_INET
        sock = socket.socket(family, socket.SOCK_STREAM)
        try:
            sock.settimeout(remaining())
            try:
                sock.connect((self._host, self._port))
            except OSError as exc:
                raise SidecarUnavailable(
                    f"cannot connect to sidecar at "
                    f"{self._host}:{self._port}: {exc.strerror or exc}"
                ) from None
            # HTTP/1.1 序列化/响应帧唯一权威 src.common.http11_framing
            # （h11 状态机）；本客户端只管 socket/截止/取消与签名校验。
            exchange = Http11Exchange(
                "POST",
                RPC_PATH,
                [
                    ("Host", f"{self._host}:{self._port}"),
                    ("Connection", "close"),
                    *signed.headers.items(),
                ],
                signed.body,
                max_body_bytes=MAX_BODY_BYTES,
            )
            payload = exchange.request_bytes
            sock.settimeout(remaining())
            try:
                sock.sendall(payload)
            except OSError as exc:
                raise SidecarUnavailable(
                    f"cannot send to sidecar: {exc.strerror or exc}"
                ) from None
            raw = self._read_response(sock, remaining, exchange)
        finally:
            sock.close()

        status, headers, body = raw
        result = parse_response(
            body,
            expected_id=signed.request_id,
            token=self._token,
            signature_header=headers.get(SIGNATURE_HEADER),
            status=status,
            method=method,
        )
        if cancel_event is not None and cancel_event.is_set():
            # Delivery fence (46B): remaining() honours cancel
            # while connecting/sending/reading, but a cancel
            # landing during the final parse segment was still
            # delivered the verdict. Only this caller's result
            # is abandoned as cancelled.
            raise SidecarCancelled()
        return result

    def _read_response(
        self, sock: socket.socket, remaining: Any, exchange: Http11Exchange
    ) -> tuple[int, dict[str, str], bytes]:
        while True:
            wait = min(0.05, remaining())
            readable, _, _ = select.select([sock], [], [], wait)
            if not readable:
                continue
            try:
                chunk = sock.recv(65536)
            except OSError as exc:
                raise SidecarUnavailable(
                    f"sidecar connection lost: {exc.strerror or exc}"
                ) from None
            try:
                response = (
                    exchange.feed(chunk) if chunk else exchange.feed_eof()
                )
            except Http11FramingError as exc:
                if exc.kind == "too_large":
                    raise SidecarError(
                        ErrorCode.REQUEST_TOO_LARGE,
                        "sidecar response exceeds size limit",
                    ) from None
                if exc.kind == "incomplete":
                    raise SidecarUnavailable(
                        "sidecar closed the connection without a full response"
                    ) from None
                raise SidecarError(
                    ErrorCode.CONTRACT_INVALID,
                    f"sidecar response is malformed: {exc.message}",
                ) from None
            if response is not None:
                return response.status, response.headers, response.body

    def handshake(
        self, *, timeout_s: float | None = None,
        cancel_event: threading.Event | None = None,
    ) -> dict[str, Any]:
        return self.call(
            "handshake", {}, timeout_s=timeout_s,
            cancel_event=cancel_event)

    def health(
        self, *, timeout_s: float | None = None,
        cancel_event: threading.Event | None = None,
    ) -> dict[str, Any]:
        return self.call(
            "health", {}, timeout_s=timeout_s,
            cancel_event=cancel_event)
