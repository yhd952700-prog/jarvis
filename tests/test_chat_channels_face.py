"""Discord/Slack/Telegram 渠道面守卫：官方整套钉版、重活
Actions、无真账号不假绿。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.chat_channels_status import chat_channels_status
    st = chat_channels_status()
    assert st["licence"] == "MIT"
    assert st["pinned_versions"] == {
        "discord": "2.7.1", "slack": "3.53.0",
        "telegram": "3.34.0"}
    assert st["runs_chat_channels"] is False
    assert st["approval_required"] is True
    assert "zero self-built" in st["note"]
    assert "NOT_VERIFIED" in st["note"]
    assert "no real account" in st["note"]
    assert "LGPL" in st["note"]


def test_heavy_poc_on_actions_only():
    wf = (ROOT / ".github/workflows/"
          "chat-channels-verify.yml").read_text()
    # Pins moved into the hash-locked requirements closure; the
    # workflow must install exactly that file with hashes enforced.
    assert "packaging/ci-chat-channels-poc-requirements.txt" in wf
    assert "--require-hashes" in wf
    req = (ROOT / "packaging/"
           "ci-chat-channels-poc-requirements.txt").read_text()
    for pin in ("discord-py==2.7.1", "slack-sdk==3.53.0",
                "aiogram==3.34.0"):
        assert pin in req
    poc = (ROOT / "scripts/chat_channels_poc.py").read_text()
    assert "NOT_VERIFIED" in poc
    assert "tamper" in poc
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert "channels = [" in pyproject
    for pin in ("discord.py==2.7.1", "slack_sdk==3.53.0",
                "aiogram==3.34.0"):
        assert pin in pyproject


def test_registered_not_runtime():
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "Discord/Slack/Telegram" in doc
    notice = (ROOT / "NOTICE.md").read_text()
    assert "discord.py (2.7.1" in notice
    assert "slack_sdk (3.53.0" in notice
    assert "aiogram (3.34.0" in notice
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: discord.py" in registry
    assert "name: slack_sdk" in registry
    assert "name: aiogram" in registry
