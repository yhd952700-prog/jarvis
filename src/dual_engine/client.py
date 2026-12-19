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

from .protocol import (
    MAX_BODY_BYTES,
    RPC_PATH,
    SIGNATURE_HEADER,
    ErrorCode,
    SidecarError,
    build_request,
    is_loopback_host,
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
        if not is_loopback_host(host):
            raise SidecarError(
                ErrorCode.NETWORK_NON_LOOPBACK,
                f"sidecar host must be a literal loopback IP, got {host!r}",
            )
        if not (1 <= port <= 65535):
            raise ValueError(f"invalid sidecar port {port!r}")
        if len(token) < 32:
            raise SidecarError(
                ErrorCode.AUTH_TOKEN_MISSING,
                "sidecar token must be at least 32 characters",
            )
        if default_timeout_s <= 0:
            raise ValueError("default_timeout_s must be positive")
        self._host = host
        self._port = port
        self._token = token
        self._default_timeout_s = default_timeout_s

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
        timeout = self._default_timeout_s if timeout_s is None else timeout_s
        if timeout <= 0:
            raise ValueError("timeout_s must be positive")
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
            request_lines = [
                f"POST {RPC_PATH} HTTP/1.1",
                f"Host: {self._host}:{self._port}",
                "Connection: close",
            ]
            request_lines.extend(
                f"{name}: {value}" for name, value in signed.headers.items()
            )
            payload = (
                "\r\n".join(request_lines).encode("ascii")
                + b"\r\n\r\n"
                + signed.body
            )
            sock.settimeout(remaining())
            try:
                sock.sendall(payload)
            except OSError as exc:
                raise SidecarUnavailable(
                    f"cannot send to sidecar: {exc.strerror or exc}"
                ) from None
            raw = self._read_response(sock, remaining)
        finally:
            sock.close()

        status, headers, body = raw
        return parse_response(
            body,
            expected_id=signed.request_id,
            token=self._token,
            signature_header=headers.get(SIGNATURE_HEADER),
            status=status,
            method=method,
        )

    def _read_response(
        self, sock: socket.socket, remaining: Any
    ) -> tuple[int, dict[str, str], bytes]:
        buffer = bytearray()
        header_end: int | None = None
        content_length: int | None = None
        status: int | None = None
        headers: dict[str, str] = {}
        while True:
            if header_end is not None and content_length is not None:
                body = bytes(buffer[header_end:])
                if len(body) >= content_length:
                    assert status is not None
                    return status, headers, body[:content_length]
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
            if not chunk:
                raise SidecarUnavailable(
                    "sidecar closed the connection without a full response"
                )
            buffer.extend(chunk)
            if len(buffer) > MAX_BODY_BYTES + 65536:
                raise SidecarError(
                    ErrorCode.REQUEST_TOO_LARGE,
                    "sidecar response exceeds size limit",
                )
            if header_end is None:
                marker = buffer.find(b"\r\n\r\n")
                if marker == -1:
                    if len(buffer) > 65536:
                        raise SidecarError(
                            ErrorCode.CONTRACT_INVALID,
                            "sidecar response headers too large",
                        )
                    continue
                header_end = marker + 4
                head = bytes(buffer[:marker]).decode("iso-8859-1")
                lines = head.split("\r\n")
                parts = lines[0].split(" ", 2)
                if len(parts) < 2 or not parts[1].isdigit():
                    raise SidecarError(
                        ErrorCode.CONTRACT_INVALID,
                        "sidecar response status line is malformed",
                    )
                status = int(parts[1])
                for line in lines[1:]:
                    name, sep, value = line.partition(":")
                    if sep:
                        headers[name.strip().lower()] = value.strip()
                raw_length = headers.get("content-length")
                if raw_length is None or not raw_length.isdigit():
                    raise SidecarError(
                        ErrorCode.CONTRACT_INVALID,
                        "sidecar response has no valid Content-Length",
                    )
                content_length = int(raw_length)
                if content_length > MAX_BODY_BYTES:
                    raise SidecarError(
                        ErrorCode.REQUEST_TOO_LARGE,
                        "sidecar response exceeds size limit",
                    )

    def handshake(self, *, timeout_s: float | None = None) -> dict[str, Any]:
        return self.call("handshake", {}, timeout_s=timeout_s)

    def health(self, *, timeout_s: float | None = None) -> dict[str, Any]:
        return self.call("health", {}, timeout_s=timeout_s)
