"""All chat-tool adapters, code-ready (Hughes approved 2026-12-26).

Official APIs first; open-source self-hosted registered; unofficial
bridges are code-frame only, default OFF, risk-labelled, never
enabled on a real account by default. Nothing is connected until
Hughes authorizes his own account and fills the token. Sending
always requires approval first; no fake success.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List

from src.common.channel_value import channel_key, channel_text_or_none


def _e(id_, kind, official, client, licence, token_env, order,
       paid=False, risk=""):
    return {"id": id_, "kind": kind, "official": official,
            "client": client, "licence": licence,
            "token_env": token_env, "order": order, "paid": paid,
            "risk": risk, "default_enabled": official}


PLATFORMS: List[Dict[str, Any]] = [
    _e("telegram", "chat", True, "grammY / Bot API", "MIT",
       "JARVIS_TELEGRAM_BOT_TOKEN", 1),
    _e("whatsapp_business", "chat", True, "WhatsApp Cloud API",
       "official API", "JARVIS_WHATSAPP_CLOUD_TOKEN", 1),
    _e("line", "chat", True, "LINE Messaging API SDK", "Apache-2.0",
       "JARVIS_LINE_CHANNEL_TOKEN", 2),
    _e("messenger", "chat", True, "Meta Graph API", "official API",
       "JARVIS_META_ACCESS_TOKEN", 2),
    _e("instagram_dm", "chat", True, "Meta Graph API", "official API",
       "JARVIS_META_ACCESS_TOKEN", 2),
    _e("slack", "chat", True, "Slack Bolt", "MIT",
       "JARVIS_SLACK_BOT_TOKEN", 3),
    _e("discord", "chat", True, "discord.js", "Apache-2.0",
       "JARVIS_DISCORD_BOT_TOKEN", 3),
    _e("teams", "chat", True, "Bot Framework SDK", "MIT",
       "JARVIS_TEAMS_APP_PASSWORD", 3),
    _e("google_chat", "chat", True, "Google Chat API",
       "official API", "JARVIS_GOOGLE_CHAT_TOKEN", 3),
    _e("dingtalk", "chat", True, "DingTalk OpenAPI", "official API",
       "JARVIS_DINGTALK_ACCESS_TOKEN", 4),
    _e("feishu", "chat", True, "Lark OpenAPI SDK", "MIT",
       "JARVIS_FEISHU_APP_SECRET", 4),
    _e("wecom", "chat", True, "Enterprise WeChat API", "official API",
       "JARVIS_WECOM_SECRET", 4),
    _e("viber", "chat", True, "Viber REST API", "official API",
       "JARVIS_VIBER_AUTH_TOKEN", 5),
    _e("kakao", "chat", True, "Kakao i Open Builder", "official API",
       "JARVIS_KAKAO_REST_KEY", 5),
    _e("zalo", "chat", True, "Zalo OA API", "official API",
       "JARVIS_ZALO_ACCESS_TOKEN", 5),
    _e("qq", "chat", True, "QQ Bot API", "official API",
       "JARVIS_QQ_BOT_TOKEN", 5),
    _e("matrix", "self_hosted", True, "matrix-nio", "Apache-2.0",
       "JARVIS_MATRIX_ACCESS_TOKEN", 6),
    _e("mattermost", "self_hosted", True, "mattermostdriver", "MIT",
       "JARVIS_MATTERMOST_TOKEN", 6),
    _e("rocketchat", "self_hosted", True, "Rocket.Chat API",
       "official API", "JARVIS_ROCKETCHAT_TOKEN", 6),
    _e("zulip", "self_hosted", True, "zulip", "Apache-2.0",
       "JARVIS_ZULIP_API_KEY", 6),
    _e("wechat_personal", "unofficial_bridge", False,
       "Wechaty-class bridge", "Apache-2.0", "", 9,
       risk="unofficial; ban risk; default off, never enable real account by default"),
    _e("whatsapp_personal", "unofficial_bridge", False, "Baileys",
       "MIT", "", 9,
       risk="unofficial; ban risk; default off, never enable real account by default"),
    _e("signal", "unofficial_bridge", False, "signal-cli bridge",
       "GPL-3.0 (external process only)", "", 9,
       risk="unofficial bot use; default off"),
    _e("imessage", "unofficial_bridge", False, "Mac bridge", "n/a",
       "", 9, risk="no official API; default off"),
]

_BY_ID = {p["id"]: p for p in PLATFORMS}


def list_chat_platforms() -> List[Dict[str, Any]]:
    out = []
    for p in sorted(PLATFORMS, key=lambda x: (x["order"], x["id"])):
        connected = bool(p["token_env"] and os.environ.get(p["token_env"]))
        out.append({**p, "connected": connected,
                    "status": "connected" if connected else "not_connected"})
    return out


def send(platform: str, text: Any, approval_id: Any = None) -> Dict[str, Any]:
    entry = _BY_ID.get(channel_key(platform))
    if entry is None:
        return {"ok": False, "reason": "unknown_platform"}
    if channel_text_or_none(text) is None:
        return {"ok": False, "reason": "bad_text"}
    if not isinstance(approval_id, str) or not approval_id.strip():
        return {"ok": False, "reason": "approval_required"}
    if not entry["official"]:
        return {"ok": False, "reason": "unofficial_bridge_default_off"}
    if not os.environ.get(entry["token_env"], ""):
        return {"ok": False, "reason": "not_connected_hughes_authorizes_first"}
    return {"ok": False, "reason": "sender_not_wired_yet"}
