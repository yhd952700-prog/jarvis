"""Discord/Slack/Telegram channel SDK status single exit.

逐面换开源渠道面选一 (whole official set, Python side):
- Discord: discord.py 2.7.1 (MIT, Rapptz) over discord.js
  (Apache-2.0, JS second runtime for a Python gateway).
- Slack: slack_sdk 3.53.0 (MIT, Slack official SDK incl.
  SignatureVerifier + WebClient + Block Kit models) over
  Bolt JS (same JS-runtime reason; Bolt Python rides slack_sdk).
- Telegram: aiogram 3.34.0 (MIT) over python-telegram-bot
  (LGPL-3.0-only, licence-restricted for this repo) and grammY
  (MIT but JS runtime).

Whole official usage = optional [channels] extra exact pins,
proven account-free by scripts/chat_channels_poc.py on the
chat-channels-verify Actions runner (offline SDK surface:
intents/embed/tree, signature verify + tamper reject, update
parse + keyboard serialization). Boundary (honest, no fake
green): no real Discord/Slack/Telegram account or bot token
is connected; real send/read NOT_VERIFIED. Shipped channel
authority stays src/ai/channels.py (Telegram webhook/sender,
whitelist, approval) plus chat_adapters registry labels;
zero self-built lines deleted. Wiring the SDKs as transport
needs Hughes connecting his own bots + approval/Space gates
+ authority ruling against the shipped sender. This exit only
reports status; nothing is imported or executed here.
"""
from __future__ import annotations

from typing import Any

__all__ = ["chat_channels_status", "CHANNEL_SDK_PINS"]

CHANNEL_SDK_PINS = {
    "discord": ("discord.py", "2.7.1", "MIT"),
    "slack": ("slack_sdk", "3.53.0", "MIT"),
    "telegram": ("aiogram", "3.34.0", "MIT"),
}


def chat_channels_status() -> dict[str, Any]:
    return {
        "provider": "discord.py+slack_sdk+aiogram",
        "licence": "MIT",
        "pinned_versions": {
            channel: version
            for channel, (_pkg, version, _lic)
            in CHANNEL_SDK_PINS.items()
        },
        "packages": {
            channel: pkg
            for channel, (pkg, _version, _lic)
            in CHANNEL_SDK_PINS.items()
        },
        "bundled": False,
        "runs_chat_channels": False,
        "approval_required": True,
        "note": (
            "status only; MIT whole official set optional "
            "[channels] extra exact pins (discord.py 2.7.1, "
            "slack_sdk 3.53.0 official, aiogram 3.34.0; "
            "python-telegram-bot LGPL-3.0 loser), Actions "
            "account-free POC only, no real account connected, "
            "zero self-built deleted, shipped authority stays "
            "src/ai/channels.py, real-account send/read "
            "NOT_VERIFIED"
        ),
    }
