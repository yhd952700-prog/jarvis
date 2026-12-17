"""授权中间件（E19）：默认关，开启且许可证无效时拦截。

口径与 license.enforce 一致：``JARVIS_LICENSE_REQUIRED=1`` 才开启；
自用版从不设置，中间件逐请求只做一次环境变量检查、零影响。
开启后：许可证 valid 才放行；expired/revoked/invalid/missing 一律
403（JSON 明示状态与原因）。豁免路径：健康检查与许可证状态/校验
端点本身——否则证过期后连查状态、换新证的路都被堵死。
纯 ASGI，不依赖 BaseHTTPMiddleware 语义。
"""

from __future__ import annotations

import json
from typing import Any

from .license import enforce, licensing_enabled

EXEMPT_PREFIXES = ("/health", "/v1/health", "/v1/license/", "/v1/commerce/")


class LicenseGateMiddleware:
    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope.get("type") != "http" or not licensing_enabled():
            await self.app(scope, receive, send)
            return
        path = str(scope.get("path") or "")
        if path.startswith(EXEMPT_PREFIXES):
            await self.app(scope, receive, send)
            return
        verdict = enforce()
        if verdict.get("allowed"):
            await self.app(scope, receive, send)
            return
        status = verdict.get("status") or {}
        body = json.dumps(
            {
                "detail": {
                    "code": "license_required",
                    "status": status.get("status"),
                    "message": status.get("reason") or "许可证无效",
                }
            },
            ensure_ascii=False,
        ).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": 403,
                "headers": [
                    (b"content-type", b"application/json; charset=utf-8"),
                    (b"content-length", str(len(body)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
