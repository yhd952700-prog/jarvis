"""请求级计时中间件（I片A，2026-12-21 Windows L04/L06 星饿取证）。

纯 ASGI、最外层注册：

- 到达即落 ``evt=request.arrived``（探针路径除外，防刷屏）。内层
  中间件/处理链卡死时，日志里有「哪个请求进来了没出去」——旧
  logging 中间件只在响应完成后打一行，卡死请求无声（run
  50909924529 只能靠 watchdog 栈猜）。
- 响应分段计时：handler_ms=到达->响应头、body_ms=响应头->响应
  体发完、total_ms=全程；总耗时超阈值（默认 2s，
  ``JARVIS_SLOW_REQUEST_S`` 可调）打 ``evt=request.slow`` WARNING。
- 异常路径同样打 slow（若超阈值）并原样上抛，不吞不改。

只读 scope 的 method/path，不碰 body/凭证；日志失败绝不影响请求。
"""

from __future__ import annotations

import logging
import os
import time

logger = logging.getLogger(__name__)

#: 高频探针不打到达日志（完成日志仍由内层 logging 中间件打）。
PROBE_PATHS = frozenset({"/v1/health", "/v1/startup", "/v1/ready"})


def _slow_threshold_s() -> float:
    try:
        return max(0.0, float(os.environ.get("JARVIS_SLOW_REQUEST_S") or 2.0))
    except ValueError:
        return 2.0


class RequestTimingMiddleware:
    def __init__(self, app, slow_threshold_s: float | None = None):
        self.app = app
        self.slow_threshold_s = (
            _slow_threshold_s() if slow_threshold_s is None
            else float(slow_threshold_s)
        )

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        method = scope.get("method", "")
        path = scope.get("path", "")
        arrived = time.monotonic()
        if path not in PROBE_PATHS:
            try:
                logger.info(
                    "evt=request.arrived method=%s path=%s", method, path)
            except Exception:  # noqa: BLE001 - 日志不能拖垮请求
                pass
        state = {"status": 0, "response_start_at": None}

        async def timed_send(message):
            if message.get("type") == "http.response.start":
                state["status"] = int(message.get("status") or 0)
                state["response_start_at"] = time.monotonic()
            await send(message)

        try:
            await self.app(scope, receive, timed_send)
        finally:
            finished = time.monotonic()
            total = finished - arrived
            if total >= self.slow_threshold_s:
                start_at = state["response_start_at"]
                handler_ms = (
                    (start_at - arrived) * 1000.0
                    if start_at is not None else total * 1000.0
                )
                body_ms = (
                    (finished - start_at) * 1000.0
                    if start_at is not None else 0.0
                )
                try:
                    logger.warning(
                        "evt=request.slow method=%s path=%s status=%s "
                        "handler_ms=%.1f body_ms=%.1f total_ms=%.1f",
                        method, path, state["status"],
                        handler_ms, body_ms, total * 1000.0,
                    )
                except Exception:  # noqa: BLE001
                    pass
