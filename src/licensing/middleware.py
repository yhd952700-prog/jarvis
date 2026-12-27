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

EXEMPT_PREFIXES = ("/health", "/v1/health", "/v1/license/")


class LicenseGateMiddleware:
    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        # gateway-check c: garbage scope passes through; verdict
        # shapes judged in gateway_value (only true True allows,
        # container status/reason never ride the 403 body), and an
        # enforce() fault fails closed without echoing its text.
        from ..common.gateway_value import (
            license_verdict_parts, path_label, scope_or_none)

        judged_scope = scope_or_none(scope)
        if (judged_scope is None or judged_scope.get("type") != "http"
                or not licensing_enabled()):
            await self.app(scope, receive, send)
            return
        if path_label(judged_scope.get("path")).startswith(EXEMPT_PREFIXES):
            await self.app(scope, receive, send)
            return
        try:
            allowed, status_label, reason = license_verdict_parts(enforce())
        except Exception:  # noqa: BLE001 - fault reads invalid, no echo
            allowed, status_label, reason = (False, "invalid", "许可证无效")
        if allowed:
            await self.app(scope, receive, send)
            return
        body = json.dumps(
            {
                "detail": {
                    "code": "license_required",
                    "status": status_label,
                    "message": reason,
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
