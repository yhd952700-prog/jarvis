"""渠道 webhook 挂载回归（Step 1 WhatsApp 小建造，2026-12-02）。

钉住 2026-12-02 核验出的断路：整组渠道路由曾挂在
``dependencies=[Depends(_require_human)]`` 下，Twilio/Telegram 的签名
推送不带 bearer token，先被挂载依赖挡成 401，端点内签名校验没机会跑。
修复后整组路由不挂全局人类鉴权，鉴权在各端点内做（routines 同款做法）。

本文件用 ``get_app()`` 起整机（不是只挂渠道路由的裸 FastAPI），
验挂载后的真实行为：

* WhatsApp：有效签名 + 无 bearer → 200；错签名 → 401；渠道没开时
  有效签名 → 409（不是 401，证明端点自己的检查在跑）。
* Telegram：有效 Secret + 无 bearer → 200；错 Secret → 401。
* 管理面：无 bearer → 401（挂载改动没有削弱管理面鉴权）；
  Owner bearer → 200（管理面仍对主人可用）。

全部 fake 签名 / fake token / 临时数据目录，不用真实 Twilio 账号、
不发真实消息。非 Owner 发来的普通消息只进聊天当参考，不触发外发。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_account_backup_endpoint_stream_r1 import PASSWORD
from test_account_backup_exportfix_r1 import _seed_full

_FAKE_TWILIO_AUTH_TOKEN = "fake-twilio-auth-token"
_FAKE_TWILIO_SID = "AC00000000000000000000000000000000"
_FAKE_TWILIO_NUMBER = "whatsapp:+14155238886"
_FAKE_OWNER_NUMBER = "whatsapp:+8613800000000"
_FAKE_TG_SECRET = "fake-telegram-webhook-secret"
_FAKE_TG_TOKEN = "fake-telegram-bot-token"
_FAKE_TG_OWNER_CHAT_ID = "999"

_WHATSAPP_URL = "http://testserver/v1/channels/webhook/whatsapp"


def _twilio_signature(url: str, params: dict, token: str) -> str:
    """按 Twilio 官方文档算法独立算签名（不调生产函数，避免自证自）。

    URL + 按键排序的参数拼接后 HMAC-SHA1，再 base64。
    """
    data = str(url)
    for key in sorted(params.keys()):
        data += str(key) + str(params[key])
    digest = hmac.new(token.encode("utf-8"), data.encode("utf-8"), hashlib.sha1).digest()
    return base64.b64encode(digest).decode("utf-8")


@pytest.fixture
def _env(monkeypatch, tmp_path):
    """每个测试一套独立路径（沿用备份轮 _env 搭法）+ 渠道凭证。"""
    import src.ai.conversation_store as conversation_module
    import src.kernels.identity as identity_module

    def apply(prefix: str) -> dict:
        base = tmp_path / prefix
        base.mkdir(parents=True, exist_ok=True)
        values = {
            "LIUHAO_HUMAN_IDENTITIES_BACKEND": "file",
            "LIUHAO_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
            "LIUHAO_HUMAN_IDENTITIES_INTEGRITY_KEY": f"{prefix}-integrity-key",
            "LIUHAO_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
            "LIUHAO_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
            "LIUHAO_ACCOUNT_BACKUP_DB": str(base / "account_backup.sqlite3"),
            "LIUHAO_ACCOUNT_MEMORY_DB": str(base / "account_memory.sqlite3"),
            "LIUHAO_ACCOUNT_USAGE_DB": str(base / "account_usage.sqlite3"),
            "CONVERSATION_DB_PATH": str(base / "conversation_store.db"),
            "LIUHAO_WORKSPACE_ROOT": str(base / "workspace"),
            "LIUHAO_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
            "LIUHAO_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
            "MEMORY_DB_PATH": str(base / "kernel_memory.db"),
            "PERSONAL_CONTEXT_DB_PATH": str(base / "personal_context.db"),
            "LIUHAO_KNOWLEDGE_DB": str(base / "knowledge_vectors.sqlite3"),
            "LIUHAO_WORKBENCH_DB": str(base / "workbench.sqlite3"),
            "LIUHAO_KNOWLEDGE_ENTERPRISE_DB": str(
                base / "knowledge_enterprise.sqlite3"
            ),
            "LIUHAO_KNOWLEDGE_MEMORY_DB": str(base / "knowledge_memory.sqlite3"),
            "LIUHAO_KNOWLEDGE_FILES_DIR": str(base / "knowledge_files"),
            "LIUHAO_DATA_DIR": str(base / "data"),
            "AUDIT_DB_PATH": str(base / "audit_store.db"),
            "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
            "LIUHAO_ALERTS_STORE_PATH": str(base / "alerts.json"),
            "LIUHAO_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
            "LIUHAO_ALLOW_REMOTE_BACKUP_EXPORT": "0",
            "LIUHAO_TWILIO_ACCOUNT_SID": _FAKE_TWILIO_SID,
            "LIUHAO_TWILIO_AUTH_TOKEN": _FAKE_TWILIO_AUTH_TOKEN,
            "LIUHAO_TWILIO_WHATSAPP_NUMBER": _FAKE_TWILIO_NUMBER,
            "LIUHAO_WHATSAPP_OWNER_NUMBER": _FAKE_OWNER_NUMBER,
            "LIUHAO_TELEGRAM_BOT_TOKEN": _FAKE_TG_TOKEN,
            "LIUHAO_TELEGRAM_WEBHOOK_SECRET": _FAKE_TG_SECRET,
            "LIUHAO_TELEGRAM_OWNER_CHAT_ID": _FAKE_TG_OWNER_CHAT_ID,
            "LIUHAO_CHANNELS_FILE": str(base / "channels.json"),
            "LIUHAO_CHANNELS_WHITELIST_FILE": str(base / "whitelist.json"),
        }
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        monkeypatch.setattr(identity_module, "_global_manager", None)
        monkeypatch.setattr(
            conversation_module,
            "_conversation_store",
            conversation_module.ConversationStore(values["CONVERSATION_DB_PATH"]),
        )
        return values

    return apply


def _whatsapp_form():
    # 非 Owner 发来的普通消息：只进聊天当参考，不触发外发、不建任务。
    return {
        "From": "whatsapp:+8613900000000",
        "Body": "你好",
        "MessageSid": "SM00000000000000000000000000000001",
    }


def _telegram_update():
    return {
        "message": {
            "message_id": 1,
            "chat": {"id": 111},
            "from": {"id": 111, "first_name": "Someone"},
            "text": "你好",
        }
    }


def test_whatsapp_webhook_valid_signature_no_bearer_returns_200(_env):
    """断路回归：有效签名 + 无 bearer 必须 200（旧挂载下是 401）。"""
    from src.ai.channels import enable_channel
    from src.gateway.main import get_app

    _env("wa200")
    enable_channel("whatsapp")
    form = _whatsapp_form()
    signature = _twilio_signature(_WHATSAPP_URL, form, _FAKE_TWILIO_AUTH_TOKEN)
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/channels/webhook/whatsapp",
            data=form,
            headers={"X-Twilio-Signature": signature},
        )
    assert resp.status_code == 200, resp.text
    assert resp.json().get("ok") is True


def test_whatsapp_webhook_bad_signature_returns_401(_env):
    """错签名 → 401，端点内签名校验在跑。"""
    from src.ai.channels import enable_channel
    from src.gateway.main import get_app

    _env("wa401")
    enable_channel("whatsapp")
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/channels/webhook/whatsapp",
            data=_whatsapp_form(),
            headers={"X-Twilio-Signature": "bad-signature"},
        )
    assert resp.status_code == 401, resp.text
    assert "bad_twilio_signature" in resp.text


def test_whatsapp_webhook_channel_not_enabled_returns_409_not_401(_env):
    """渠道没开时有效签名 → 409（不是 401）：端点自己的检查在跑。"""
    from src.gateway.main import get_app

    _env("wa409")
    form = _whatsapp_form()
    signature = _twilio_signature(_WHATSAPP_URL, form, _FAKE_TWILIO_AUTH_TOKEN)
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/channels/webhook/whatsapp",
            data=form,
            headers={"X-Twilio-Signature": signature},
        )
    assert resp.status_code == 409, resp.text
    assert "channel_not_ready" in resp.text


def test_telegram_webhook_valid_secret_no_bearer_returns_200(_env):
    """Telegram 同款断路回归：有效 Secret + 无 bearer 必须 200。"""
    from src.ai.channels import enable_channel
    from src.gateway.main import get_app

    _env("tg200")
    enable_channel("telegram")
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/channels/webhook/telegram",
            json=_telegram_update(),
            headers={"X-Telegram-Bot-Api-Secret-Token": _FAKE_TG_SECRET},
        )
    assert resp.status_code == 200, resp.text
    assert resp.json().get("ok") is True


def test_telegram_webhook_bad_secret_returns_401(_env):
    """Telegram 错 Secret → 401。"""
    from src.ai.channels import enable_channel
    from src.gateway.main import get_app

    _env("tg401")
    enable_channel("telegram")
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/channels/webhook/telegram",
            json=_telegram_update(),
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
        )
    assert resp.status_code == 401, resp.text
    assert "bad_webhook_secret" in resp.text


def test_channels_management_still_requires_human(_env):
    """挂载改动没有削弱管理面：无 bearer 时管理端点仍拒绝。"""
    from src.gateway.main import get_app

    _env("mgmt401")
    with TestClient(get_app()) as client:
        assert client.get("/v1/channels").status_code == 401
        assert (
            client.post("/v1/channels/whatsapp/disable").status_code == 401
        )


def test_channels_management_root_bearer_still_works(_env):
    """管理面仍对主人可用：Owner bearer → 200。"""
    from src.gateway.auth import rotate_credential
    from src.gateway.main import get_app

    _seed_full(_env)
    assert rotate_credential("root1", PASSWORD) is True
    with TestClient(get_app()) as client:
        login = client.post(
            "/v1/auth/login", json={"principal": "root1", "secret": PASSWORD}
        )
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        resp = client.get("/v1/channels", headers=headers)
    assert resp.status_code == 200, resp.text
    names = [c["name"] for c in resp.json()["channels"]]
    assert "whatsapp" in names and "telegram" in names
