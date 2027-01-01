"""Account-free POC for Discord/Slack/Telegram channel SDKs.

Runs on the chat-channels-verify Actions runner only. Proves
the pinned whole official sets install and their SDK surface
truly runs offline with no real account: discord.py intents/
embed/command-tree, slack_sdk official signature verify with
tamper reject, aiogram update parse + keyboard serialization.
No network call to Discord/Slack/Telegram and no fake token
success is claimed; real-account send/read is NOT_VERIFIED
(Hughes connects his own bots; wiring stays behind Jarvis
approval gates + Space isolation).
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.metadata
import time

PINS = {"discord.py": "2.7.1", "slack-sdk": "3.53.0",
        "aiogram": "3.34.0"}


def check_pins() -> None:
    for dist, pin in PINS.items():
        got = importlib.metadata.version(dist)
        print(dist, "version", got)
        assert got == pin, f"{dist} pin mismatch {got} != {pin}"


def check_discord() -> None:
    import discord
    from discord import app_commands

    intents = discord.Intents.default()
    intents.message_content = True
    assert intents.message_content is True
    embed = discord.Embed(title="jarvis", description="poc")
    payload = embed.to_dict()
    assert payload["title"] == "jarvis"
    client = discord.Client(intents=intents)
    tree = app_commands.CommandTree(client)

    @tree.command(name="ping", description="poc ping")
    async def ping(interaction):  # noqa: ANN001 - SDK shape
        await interaction.response.send_message("pong")

    names = [c.name for c in tree.get_commands()]
    print("discord commands", names)
    assert names == ["ping"]


def check_slack() -> None:
    from slack_sdk.models.blocks import SectionBlock
    from slack_sdk.signature import SignatureVerifier
    from slack_sdk.web import WebClient

    secret = "poc-signing-secret"
    body = "token=x&text=hello"
    ts = str(int(time.time()))
    base = f"v0:{ts}:{body}".encode()
    sig = "v0=" + hmac.new(
        secret.encode(), base, hashlib.sha256).hexdigest()
    verifier = SignatureVerifier(secret)
    assert verifier.is_valid(body, ts, sig), "valid sig rejected"
    # Tampered body must fail closed, never fake green.
    assert not verifier.is_valid(body + "x", ts, sig), \
        "tampered body accepted"
    block = SectionBlock(text="hello").to_dict()
    assert block["type"] == "section"
    client = WebClient(token="xoxb-poc-not-real")
    assert client.token == "xoxb-poc-not-real"
    print("slack signature verify + tamper reject ok")


def check_telegram() -> None:
    from aiogram import Bot, Dispatcher, Router
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Update

    bot = Bot(token="123456:ABC-poc-not-real-token")
    assert bot.id == 123456
    router = Router()

    @router.message()
    async def echo(message):  # noqa: ANN001 - SDK shape
        await message.answer(message.text or "")

    dp = Dispatcher()
    dp.include_router(router)
    update = Update.model_validate({
        "update_id": 1,
        "message": {
            "message_id": 2, "date": 1700000000,
            "chat": {"id": 3, "type": "private"},
            "from": {"id": 4, "is_bot": False,
                     "first_name": "Hughes"},
            "text": "hello",
        },
    })
    assert update.message.text == "hello"
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="ok", callback_data="ok")]])
    assert kb.model_dump()["inline_keyboard"][0][0][
        "callback_data"] == "ok"
    print("aiogram update parse + keyboard ok")


def main() -> int:
    check_pins()
    check_discord()
    check_slack()
    check_telegram()
    print("PASS account-free SDK surface; real-account "
          "send/read NOT_VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
