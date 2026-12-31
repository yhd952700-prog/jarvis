"""sidecar 不可用诚实降级 503（2026-12-23 live E2E 实测 500 后修复）。

依赖 TS 判定的端点在 sidecar 启动超时被锁 FAILED 后一律 500，
用户无从知道是判定服务没起来。全局 handler 把
SidecarUnavailableError / SidecarError 映射为 503
sidecar_unavailable；已逐端点映射的路径不受影响。
"""
from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

from src.dual_engine.computer import SidecarUnavailableError
from src.dual_engine.protocol import ErrorCode, SidecarError
from src.gateway.main import get_app


def _request():
    return SimpleNamespace(
        state=SimpleNamespace(trace_id="trace-e2e"),
        url=SimpleNamespace(path="/v1/projects"),
        method="GET",
    )


def test_sidecar_errors_map_to_503_not_500():
    app = get_app()
    for exc_type, exc in (
        (SidecarUnavailableError,
         SidecarUnavailableError("sidecar_failed: startup timeout")),
        (SidecarError,
         SidecarError(ErrorCode.SIDECAR_UNAVAILABLE, "sidecar down")),
    ):
        handler = app.exception_handlers[exc_type]
        response = asyncio.run(handler(_request(), exc))
        assert response.status_code == 503
        body = json.loads(response.body)
        assert body["error"] == "sidecar_unavailable"
        assert "双引擎" in body["detail"]
        # 异常原文（内部细节）不上屏
        assert "startup timeout" not in body["detail"]
        assert "sidecar down" not in body["detail"]
