"""多渠道接入的网关入口（七家合并 P4 → C-额外任务 3）。

* ``GET /v1/channels`` — 渠道状态（Owner 可见）：是否接线、凭证配了
  没有、开关、Hughes 自己接通的步骤。
* ``POST /v1/channels/{name}/enable|disable`` — Owner 开关渠道；
  没配凭证时 409（不假装连上了）。
* ``POST /v1/channels/webhook/telegram`` — Telegram 推送入口：
  不走人类登录，认 ``X-Telegram-Bot-Api-Secret-Token``（没配 Secret
  时拒绝一切推送）。
* ``POST /v1/channels/webhook/whatsapp`` — Twilio WhatsApp 推送入口：
  不走人类登录，认 Twilio 请求签名（``X-Twilio-Signature``）。
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import logging
import os
import threading
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from .approvals import require_root_principal
from src.kernels.audit.state_change import make_state_auditor

logger = logging.getLogger(__name__)


_audit = make_state_auditor(logger, "channels")


# Bounded admission for the sync webhook chain (verify/normalize/
# deliver/reply, incl. network send): bare to_thread admitted
# unbounded (probe: 20 concurrent deliveries all admitted queued
# in the default executor, zero refusals; a hung sender queued
# every later webhook behind it, and SSE q.get waits starved the
# same pool).  Full fails fast 503 retryable channel_busy before
# touching verify/deliver (platform retries; nothing delivered
# yet), slot released only when the worker thread truly ends so
# cancel cannot free it early or double-deliver.
_CHANNEL_BLOCKING_LOCK = threading.Lock()
_CHANNEL_BLOCKING_INFLIGHT = 0
_CHANNEL_BLOCKING_POOL: concurrent.futures.ThreadPoolExecutor | None = None


def _max_channel_blocking_in_flight() -> int:
    raw = (os.environ.get("JARVIS_CHANNEL_MAX_BLOCKING_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(64, value))


async def _run_channel_blocking(fn, *args):
    global _CHANNEL_BLOCKING_INFLIGHT, _CHANNEL_BLOCKING_POOL
    with _CHANNEL_BLOCKING_LOCK:
        if _max_channel_blocking_in_flight() <= \
                _CHANNEL_BLOCKING_INFLIGHT:
            raise HTTPException(status_code=503, detail={
                "code": "channel_busy", "retryable": True,
                "message": "渠道投递繁忙，请稍后重试"})
        if _CHANNEL_BLOCKING_POOL is None:
            _CHANNEL_BLOCKING_POOL = \
                concurrent.futures.ThreadPoolExecutor(
                    max_workers=64,
                    thread_name_prefix="jarvis-channel-blocking")
        _CHANNEL_BLOCKING_INFLIGHT += 1
        pool = _CHANNEL_BLOCKING_POOL

    def _release(_future):
        global _CHANNEL_BLOCKING_INFLIGHT
        with _CHANNEL_BLOCKING_LOCK:
            _CHANNEL_BLOCKING_INFLIGHT = max(
                0, _CHANNEL_BLOCKING_INFLIGHT - 1)

    try:
        future = pool.submit(functools.partial(fn, *args))
    except BaseException:
        _release(None)
        raise
    future.add_done_callback(_release)
    return await asyncio.wrap_future(future)


# webhook 同步整链（验签/开关/归一化/投递/回执，内含判定 IPC、
# 落盘与网络发送）必须在工作线程跑：async 端点直调会冻结网关
# 事件循环（CA）。下列同步 helper 保持旧求值序与审计序，端点
# 只做 body 读取与 HTTP 状态映射。

def _telegram_precheck(headers: Dict[str, Any]) -> Optional[str]:
    """返回拒绝码（bad_secret/not_enabled）或 None（放行）。"""
    from src.ai.channels import is_enabled, verify_telegram_webhook

    if not verify_telegram_webhook(headers):
        _audit(
            "channel.webhook_refused", principal_id="system", outcome="deny",
            details={"channel": "telegram", "reason": "bad_or_missing_secret"},
            correlation_id="",
        )
        return "bad_secret"
    if not is_enabled("telegram"):
        return "not_enabled"
    return None


def _telegram_deliver(update: Dict[str, Any]) -> Dict[str, Any]:
    from src.ai.channels import (
        deliver_inbound,
        make_sender,
        normalize_telegram_update,
    )

    message = normalize_telegram_update(update)
    if message is None:
        return {"ok": True, "handled": False, "reason": "不是文字消息或审批回调"}
    replier = None
    try:
        sender = make_sender("telegram")
        replier = lambda text: sender.send_message(message.reply_target, text)  # noqa: E731
    except Exception:  # noqa: BLE001 - 发不出去就不回执，不影响收消息
        logger.warning("telegram replier unavailable", exc_info=True)
    return {"ok": True, **deliver_inbound(message, replier=replier)}


def _whatsapp_sync(url: str, params: Dict[str, str],
                   signature: str) -> tuple:
    """返回 (拒绝码|None, 结果|None)，求值序与旧直调一致。"""
    from src.ai.channels import (
        deliver_inbound,
        is_enabled,
        make_sender,
        normalize_twilio_whatsapp,
        verify_twilio_signature,
    )

    if not verify_twilio_signature(url, params, signature):
        _audit(
            "channel.webhook_refused", principal_id="system", outcome="deny",
            details={"channel": "whatsapp", "reason": "bad_twilio_signature"},
            correlation_id="",
        )
        return "bad_signature", None
    if not is_enabled("whatsapp"):
        return "not_enabled", None
    message = normalize_twilio_whatsapp(params)
    if message is None:
        return None, {"ok": True, "handled": False, "reason": "不是文字消息"}
    replier = None
    try:
        sender = make_sender("whatsapp")
        replier = lambda text: sender.send_message(message.reply_target, text)  # noqa: E731
    except Exception:  # noqa: BLE001
        logger.warning("whatsapp replier unavailable", exc_info=True)
    return None, {"ok": True, **deliver_inbound(message, replier=replier)}


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/channels", tags=["channels"])

    def _require_root(viewer: Any) -> str:
        return require_root_principal(viewer, "只有 Owner 能看渠道配置")

    @router.get("")
    def list_channels_endpoint(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """渠道状态：5 个候选，含是否接线/配好凭证/开关/接通步骤。"""
        from src.ai.channels import channel_statuses

        _require_root(viewer)
        return {"channels": channel_statuses()}

    @router.post("/{name}/enable")
    def enable_channel_endpoint(
        name: str, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """开一个渠道：没接线或没配凭证时 409（不假装连上了）。"""
        from src.ai.channels import (
            ChannelNotConfiguredError,
            ChannelNotReadyError,
            enable_channel,
        )

        owner = _require_root(viewer)
        try:
            result = enable_channel(name)
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail={"code": "channel_not_found", "message": str(exc)}
            ) from exc
        except (ChannelNotReadyError, ChannelNotConfiguredError) as exc:
            _audit(
                "channel.enable_refused", principal_id=owner, outcome="deny",
                details={"channel": name, "reason": str(exc)}, correlation_id="",
            )
            raise HTTPException(
                status_code=409,
                detail={"code": "channel_not_ready", "message": str(exc)},
            ) from exc
        _audit(
            "channel.enabled", principal_id=owner, outcome="success",
            details={"channel": name}, correlation_id="",
        )
        return result

    @router.post("/{name}/disable")
    def disable_channel_endpoint(
        name: str, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """关一个渠道（开关落盘；凭证在环境变量里，不在这里动）。"""
        from src.ai.channels import disable_channel

        owner = _require_root(viewer)
        try:
            result = disable_channel(name)
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail={"code": "channel_not_found", "message": str(exc)}
            ) from exc
        _audit(
            "channel.disabled", principal_id=owner, outcome="success",
            details={"channel": name}, correlation_id="",
        )
        return result

    # ── 渠道白名单管理面（Owner 专属；变更全记审计）─────────────────

    @router.get("/{name}/whitelist")
    def get_whitelist_endpoint(
        name: str, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """查一个渠道的白名单：存储成员、env 种子、生效成员。"""
        from src.ai.channels import WIRED_CHANNELS, get_channel, whitelist_status

        _require_root(viewer)
        try:
            key = get_channel(name)["name"]
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail={"code": "channel_not_found", "message": str(exc)}
            ) from exc
        if key not in WIRED_CHANNELS:
            raise HTTPException(
                status_code=409,
                detail={"code": "channel_not_ready", "message": f"渠道「{key}」还没接入，没有白名单。"},
            )
        for entry in whitelist_status():
            if entry["channel"] == key:
                return entry
        raise HTTPException(status_code=404, detail={"code": "channel_not_found", "message": key})

    @router.post("/{name}/whitelist")
    def add_whitelist_endpoint(
        name: str, body: Dict[str, Any], viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """把一个账号加进渠道白名单。"""
        from src.ai.channels import ChannelNotReadyError, add_to_whitelist

        owner = _require_root(viewer)
        raw_member = (body or {}).get("sender_id") if isinstance(body, dict) else None
        member = raw_member if isinstance(raw_member, (str, int)) and not isinstance(raw_member, bool) else ""
        try:
            result = add_to_whitelist(name, member, actor=owner)
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail={"code": "channel_not_found", "message": str(exc)}
            ) from exc
        except ChannelNotReadyError as exc:
            raise HTTPException(
                status_code=409, detail={"code": "channel_not_ready", "message": str(exc)}
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=400, detail={"code": "bad_member", "message": str(exc)}
            ) from exc
        _audit(
            "channel.whitelist_added", principal_id=owner, outcome="success",
            details={"channel": name, "member": result["member"]}, correlation_id="",
        )
        return result

    @router.post("/{name}/whitelist/remove")
    def remove_whitelist_endpoint(
        name: str, body: Dict[str, Any], viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """从渠道白名单删一个账号（env 种子成员与删到零的两道闸会拒绝）。"""
        from src.ai.channels import ChannelNotReadyError, remove_from_whitelist

        owner = _require_root(viewer)
        raw_member = (body or {}).get("sender_id") if isinstance(body, dict) else None
        member = raw_member if isinstance(raw_member, (str, int)) and not isinstance(raw_member, bool) else ""
        try:
            result = remove_from_whitelist(name, member, actor=owner)
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail={"code": "channel_not_found", "message": str(exc)}
            ) from exc
        except ChannelNotReadyError as exc:
            raise HTTPException(
                status_code=409, detail={"code": "channel_not_ready", "message": str(exc)}
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=409, detail={"code": "whitelist_guard", "message": str(exc)}
            ) from exc
        _audit(
            "channel.whitelist_removed", principal_id=owner, outcome="success",
            details={"channel": name, "member": result["member"]}, correlation_id="",
        )
        return result

    # ── webhook：不走人类登录，认平台自己的签名 ─────────────────────

    @router.post("/webhook/telegram")
    async def telegram_webhook(request: Request) -> Dict[str, Any]:
        """Telegram 推送：Secret 验不过 401；渠道没开 409；其余一律 200。"""
        refusal = await _run_channel_blocking(
            _telegram_precheck, dict(request.headers))
        if refusal == "bad_secret":
            raise HTTPException(
                status_code=401,
                detail={"code": "bad_webhook_secret", "message": "Telegram 推送验签没过"},
            )
        if refusal == "not_enabled":
            raise HTTPException(
                status_code=409,
                detail={"code": "channel_not_ready", "message": "Telegram 渠道还没打开"},
            )
        # 严格解析（webhook-check-b）：重复键 last-wins 翻转消息、
        # NaN/Infinity、非 dict 一律 400 中性文案，不回吐异常原文。
        from src.common.callback_value import webhook_json_or_none

        update = webhook_json_or_none(await request.body())
        if update is None:
            raise HTTPException(
                status_code=400,
                detail={"code": "bad_body", "message": "推送内容不合法"},
            )
        return await _run_channel_blocking(_telegram_deliver, update)

    @router.post("/webhook/whatsapp")
    async def whatsapp_webhook(request: Request) -> Dict[str, Any]:
        """Twilio WhatsApp 推送：签名验不过 401；渠道没开 409；其余一律 200。

        注意：签名按 Twilio 收到的完整公网 URL 算；Jarvis 若在反向代理
        后面，要保证 Host 头就是 Twilio 配的那个公网地址，否则签名会对不上。
        """
        # 表单形状判定（webhook-check-b）：重复字段静默取后者会让
        # 签名面与归一化面看到不同消息，文件字段 str() 化是 repr
        # 骑行；一律 400。签名头有界。
        from src.common.callback_value import form_params_or_none

        form = await request.form()
        params = form_params_or_none(list(form.multi_items()))
        if params is None:
            raise HTTPException(
                status_code=400,
                detail={"code": "bad_body", "message": "推送内容不合法"},
            )
        signature = request.headers.get("x-twilio-signature") or ""
        if len(signature) > 512:
            signature = ""
        refusal, result = await _run_channel_blocking(
            _whatsapp_sync, str(request.url), params, signature)
        if refusal == "bad_signature":
            raise HTTPException(
                status_code=401,
                detail={"code": "bad_twilio_signature", "message": "Twilio 推送签名没过"},
            )
        if refusal == "not_enabled":
            raise HTTPException(
                status_code=409,
                detail={"code": "channel_not_ready", "message": "WhatsApp 渠道还没打开"},
            )
        return result

    return router
