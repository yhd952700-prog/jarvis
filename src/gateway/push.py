"""Web Push HTTP 面（大升级第二季 V2c）。

* ``GET /v1/push/status`` — 开关状态 + 本账号订阅数（不含端点明文列表）。
* ``GET /v1/push/vapid-key`` — 订阅用的 applicationServerKey（公钥）。
* ``POST /v1/push/enabled`` — 全局总开关（默认关；**仅 owner/root**
  可开关，P1 N1；普通账号只能登记/注销自己的订阅）。
* ``POST /v1/push/subscriptions`` — 登记本账号的浏览器订阅。
* ``DELETE /v1/push/subscriptions`` — 按 endpoint 注销本账号订阅。
* ``POST /v1/push/test`` — 给本账号全部订阅发一条测试推送。

挂载时由 ``main.py`` 加人类主权闸门。VAPID 私钥只在数据目录（0600），
本面任何响应都不含私钥与他人订阅。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    field_validator,
)

from src.tasks import webpush

from .account_context import AccountContext, deny, require_account_principal

router = APIRouter(prefix="/v1/push", tags=["push"])

#: SW 脚本单独走公开路由：浏览器拉 Service Worker 脚本不带应用 token，
#: 与主 PWA 的 /sw.js 静态文件同口径（脚本公开、不含任何密钥）。
sw_router = APIRouter(tags=["push"])

#: 推送专用 Service Worker（后端直出，作用域 /push/，不碰 PWA 主 SW、
#: 不改 dist）：只做 push → showNotification 与点击打开应用两件事。
PUSH_SW_JS = """/* Jarvis push worker (V2c) — scope /push/ */
function cleanText(value, fallback, max) {
  if (typeof value !== 'string' || !value) { return fallback; }
  return value.replace(/[\\u0000-\\u001f\\u007f-\\u009f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
    .slice(0, max) || fallback;
}
function cleanUrl(value) {
  var url = (typeof value === 'string') ? value : '/';
  /* 同源路径 only：外部/javascript: 点击目标绝不打开（push-check）。
     空白/控制符绝不许：浏览器 URL 解析会剥掉 tab/换行，
     /<换行>/evil.example 会拼成 //evil.example（push-check c）。 */
  if (url.charAt(0) === '/' && url.charAt(1) !== '/' &&
      !/[\\s\\\\\\u0000-\\u001f\\u007f]/.test(url)) {
    return url.slice(0, 512);
  }
  return '/';
}
self.addEventListener('push', function (event) {
  var data = {};
  try { if (event.data) data = event.data.json() || {}; } catch (e) {}
  if (typeof data !== 'object' || data === null ||
      Array.isArray(data)) { data = {}; }
  event.waitUntil(self.registration.showNotification(
    cleanText(data.title, '贾维斯', 200), {
    body: cleanText(data.body, '', 1000),
    icon: '/icon-192.png',
    badge: '/icon-192.png',
    tag: cleanText(data.tag, 'jarvis-push', 128),
    data: { url: cleanUrl(data.url) }
  }));
});
self.addEventListener('notificationclick', function (event) {
  event.notification.close();
  var url = cleanUrl(event.notification.data && event.notification.data.url);
  event.waitUntil(clients.openWindow(url));
});
"""


def _require_self(context: AccountContext) -> str:
    # Exact shapes only (push-check-b): a garbage viewed marker
    # (0/False/"") never reads as self, and the principal itself
    # is judged before any push surface trusts it.
    from src.common.notify_value import push_account_or_none

    if getattr(context, "viewed_as_by", None) is not None:
        raise deny(403, "ACCOUNT_SCOPE_DENIED", "无权执行该操作")
    principal = push_account_or_none(getattr(context, "principal", None))
    if principal is None:
        raise deny(403, "ACCOUNT_SCOPE_DENIED", "无权执行该操作")
    return principal


def _require_owner(context: AccountContext) -> str:
    """全局推送开关仅 owner/root（P1 N1）：普通已认证账号只能管
    自己订阅（登记/注销/测试），不能开关全体账号共用的总开关。"""
    account = _require_self(context)
    if not (getattr(context, "is_owner", False) is True
            or getattr(context, "is_root", False) is True):
        raise deny(403, "ACCOUNT_SCOPE_DENIED", "无权执行该操作")
    return account


class EnabledRequest(BaseModel):
    # Extra fields refuse, never drop: expiration_time
    # (snake) was silently ignored into an immortal
    # subscription, shadow fields beside exact ones
    # rode unjudged (subscription-check b).
    model_config = ConfigDict(extra="forbid")

    # 严格布尔：字符串 "false"/1 不许被强制转换开关推送。
    enabled: StrictBool


class SubscriptionRequest(BaseModel):
    # Extra fields refuse, never drop: expiration_time
    # (snake) was silently ignored into an immortal
    # subscription, shadow fields beside exact ones
    # rode unjudged (subscription-check b).
    model_config = ConfigDict(extra="forbid")

    endpoint: str = Field(..., min_length=10, max_length=2048)
    keys: Dict[str, str]
    # Browser PushSubscription.expirationTime (epoch ms or
    # null): carried through and judged, never silently
    # dropped into an immortal subscription (subscription-check).
    expirationTime: Optional[StrictInt] = None

    @field_validator("keys")
    @classmethod
    def _keys_bounded(cls, value: Dict[str, str]) -> Dict[str, str]:
        # 订阅键只有 p256dh/auth 两项；无界 dict/超长值在
        # 网关面就拒绝，不进订阅判定面（push-check）。
        if len(value) > 8 or any(len(k) > 64 or len(v) > 256
                                 for k, v in value.items()):
            raise ValueError("订阅 keys 不合法。")
        return value


class UnsubscribeRequest(BaseModel):
    # Extra fields refuse, never drop: expiration_time
    # (snake) was silently ignored into an immortal
    # subscription, shadow fields beside exact ones
    # rode unjudged (subscription-check b).
    model_config = ConfigDict(extra="forbid")

    endpoint: str = Field(..., min_length=10, max_length=2048)


@router.get("/status")
def push_status(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return webpush.push_status(_require_self(context))


@router.get("/vapid-key")
def push_vapid_key(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    _require_self(context)
    if not webpush.push_enabled():
        raise HTTPException(status_code=409, detail="推送总开关还没开。")
    try:
        return {"public_key": webpush.vapid_public_key()}
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/enabled")
def push_set_enabled(
    body: EnabledRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    _require_owner(context)
    try:
        return webpush.set_push_enabled(body.enabled)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/subscriptions")
def push_subscribe(
    body: SubscriptionRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    account = _require_self(context)
    try:
        return webpush.add_subscription(
            account, {"endpoint": body.endpoint, "keys": body.keys,
                      "expirationTime": body.expirationTime}
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/subscriptions")
def push_unsubscribe(
    body: UnsubscribeRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    account = _require_self(context)
    try:
        return webpush.remove_subscription(account, body.endpoint)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/test")
def push_test(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    account = _require_self(context)
    return webpush.send_push(webpush.TEST_PUSH, account=account)


@sw_router.get("/v1/push/sw.js")
def push_service_worker() -> Response:
    """推送 SW 脚本：公开（脚本本身不含任何密钥），带作用域放行头。"""
    return Response(
        content=PUSH_SW_JS,
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/push/", "Cache-Control": "no-cache"},
    )
