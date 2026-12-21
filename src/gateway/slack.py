"""Slack 入站接收端（Step 1 Slack 小建造，2026-12-02）。

挂载：main.py 里单独挂，不挂全局 ``_require_human``——Slack 的推送
不带 bearer，鉴权靠 ``X-Slack-Signature`` +
``X-Slack-Request-Timestamp`` 在端点内验（channels webhook /
connection-center 回调同款做法）。

端点：
  POST ``/v1/slack/events``      Events API：``url_verification`` 回
                                 challenge；其余事件验签后走
                                 ``SlackAdapter.parse_webhook_payload``
                                 解析，只回解析结果，不代发任何消息、
                                 不触发任何外发动作。
  POST ``/v1/slack/interactive`` 交互回调（按钮/快捷方式等）：form
                                 编码，``payload`` 字段为 JSON；验签后走
                                 ``SlackAdapter.parse_interactive_payload``
                                 解析，只回解析结果。

验签失败 → 401（``bad_slack_signature``）；重放（时间戳超 5 分钟）
→ 401（同一码）；Slack 未连接（无 Signing Secret）→ 409
（``not_configured``）；body 不是 JSON / payload 字段缺失 → 400。
"""

from __future__ import annotations

import json
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Request

from .connection_center import get_center
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.slack_adapter import SlackAdapter

slack_webhook_router = APIRouter(prefix="/v1/slack", tags=["slack"], deprecated=True)


def _verifier() -> SlackAdapter:
    """只做验签/解析的适配器：不需发消息、不联网、不启用真实调用。"""
    from src.integrations.connect_apps import slack_account_credentials
    creds = slack_account_credentials(get_center())
    if not creds:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "not_configured",
                "message": "Slack 还没接通：请先在连接中心连 Slack（Bot Token + Signing Secret）。",
            },
        )
    return SlackAdapter(
        IntegrationConfig(
            name="slack",
            base_url="https://slack.com/api",
            auth_type=AuthType.BEARER_TOKEN,
            api_key=creds["bot_token"],
            webhook_secret=creds["signing_secret"],
        )
    )


def _verify_or_401(adapter: SlackAdapter, body: bytes, request: Request) -> str:
    """验签并返回解码后的请求体字符串。

    注意：适配器 ``verify_webhook_signature`` 的 body 参数是 ``str``
    （方法内直接拼 ``f"v0:{timestamp}:{body}"``），传 bytes 会把
    ``b'...'`` 字面量拼进 HMAC 基串、签名永远对不上——这里先解码。
    """
    try:
        body_str = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400, detail=f"Slack 请求体不是合法 UTF-8：{exc}"
        ) from exc
    signature = request.headers.get("X-Slack-Signature", "")
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    if not adapter.verify_webhook_signature(body_str, signature, timestamp):
        raise HTTPException(
            status_code=401,
            detail={
                "code": "bad_slack_signature",
                "message": "Slack 签名校验失败：签名不对或时间戳超过 5 分钟（防重放）。",
            },
        )
    return body_str


@slack_webhook_router.post("/events")
async def slack_events(request: Request) -> Dict[str, Any]:
    """Events API 接收端：验签 → url_verification 回 challenge → 其余解析后回结果。"""
    body = await request.body()
    adapter = _verifier()
    body_str = _verify_or_401(adapter, body, request)
    try:
        payload = json.loads(body_str)
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"Slack 事件体不是合法 JSON：{exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Slack 事件体须为 JSON 对象。")
    if payload.get("type") == "url_verification":
        return {"challenge": payload.get("challenge", "")}
    parsed = adapter.parse_webhook_payload(payload)
    if parsed is None:
        return {"ok": True, "handled": False, "message": None}
    return {
        "ok": True,
        "handled": True,
        "message": {
            "type": "message",
            "channel": parsed.channel,
            "user": parsed.user,
            "text": parsed.text,
            "timestamp": parsed.ts,
            "thread_ts": parsed.thread_ts,
        },
    }


@slack_webhook_router.post("/interactive")
async def slack_interactive(request: Request) -> Dict[str, Any]:
    """交互回调接收端：form 编码，payload 字段为 JSON；验签后解析，只回解析结果。"""
    body = await request.body()
    adapter = _verifier()
    _verify_or_401(adapter, body, request)
    form = await request.form()
    raw_payload = form.get("payload", "")
    if not raw_payload:
        raise HTTPException(status_code=400, detail="交互回调缺少 payload 字段。")
    try:
        payload = json.loads(raw_payload)
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"交互回调 payload 不是合法 JSON：{exc}"
        ) from exc
    parsed = adapter.parse_interactive_payload(payload)
    return {
        "ok": True,
        "actions": [
            {
                "action_id": a.action_id,
                "block_id": a.block_id,
                "action_type": a.action_type,
                "value": a.value,
                "user_id": a.user_id,
                "channel_id": a.channel_id,
                "message_ts": a.message_ts,
                "team_id": a.team_id,
                "trigger_id": a.trigger_id,
                "response_url": a.response_url,
            }
            for a in parsed
        ],
    }
