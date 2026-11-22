"""S3-2 纠错回路网关面：按 Bot 列出/新增/撤销 + 全局端点。

走真实 FastAPI + 真实 JWT + 真实规矩库文件（临时目录隔离），口径见
src/ai/correction_rules.py：撤销留痕不删史、列表默认给对该 Bot 生效
的集合（全局 + 专属）。
"""

from __future__ import annotations

import os
import tempfile

os.environ.setdefault(
    "LIUHAO_WORKSPACE_ROOT", tempfile.mkdtemp(prefix="liuhao-corr-gw-")
)

import pytest
from fastapi.testclient import TestClient

from src.ai import correction_rules as cr
from src.gateway.ai_management import AIStateManager
from src.gateway.main import get_app

BOT = "liuhao-default"


def _auth_headers() -> dict:
    from src.security import get_jwt_handler

    token, _payload = get_jwt_handler().create_token(
        subject="test-human", metadata={"kind": "human", "scope": "L0"}
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("LIUHAO_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("LIUHAO_CORRECTION_RULES_DB", str(tmp_path / "rules.json"))
    cr.reset_default_store()
    AIStateManager._instance = None
    yield
    cr.reset_default_store()
    AIStateManager._instance = None


@pytest.fixture
def client():
    with TestClient(get_app()) as c:
        yield c, _auth_headers()


def test_bot_rule_add_list_revoke_flow(client):
    c, headers = client
    created = c.post(
        f"/v1/employees/{BOT}/correction-rules",
        json={"content": "周报先给结论", "source": "你这周报写反了"},
        headers=headers,
    )
    assert created.status_code == 200, created.text
    rule = created.json()["rule"]
    assert rule["bot"] == BOT
    assert rule["status"] == "active"
    assert rule["source"] == "你这周报写反了"

    listed = c.get(f"/v1/employees/{BOT}/correction-rules", headers=headers)
    assert listed.status_code == 200, listed.text
    assert [r["id"] for r in listed.json()["rules"]] == [rule["id"]]

    revoked = c.post(
        f"/v1/employees/{BOT}/correction-rules/{rule['id']}/revoke",
        json={"reason": "口径变了"},
        headers=headers,
    )
    assert revoked.status_code == 200, revoked.text
    assert revoked.json()["rule"]["status"] == "revoked"
    assert revoked.json()["rule"]["revoke_reason"] == "口径变了"

    # 撤销后默认列表消失；include_revoked 仍可查（留痕不删史）。
    after = c.get(f"/v1/employees/{BOT}/correction-rules", headers=headers)
    assert after.json()["rules"] == []
    kept = c.get(
        f"/v1/employees/{BOT}/correction-rules?include_revoked=true",
        headers=headers,
    )
    assert [r["id"] for r in kept.json()["rules"]] == [rule["id"]]


def test_global_rule_visible_in_bot_effective_list(client):
    c, headers = client
    created = c.post(
        "/v1/employees/correction-rules/global",
        json={"content": "所有回复只用中文", "source": "别夹英文"},
        headers=headers,
    )
    assert created.status_code == 200, created.text
    assert created.json()["rule"]["bot"] == "*"

    global_list = c.get("/v1/employees/correction-rules/global", headers=headers)
    assert [r["content"] for r in global_list.json()["rules"]] == ["所有回复只用中文"]

    effective = c.get(f"/v1/employees/{BOT}/correction-rules", headers=headers)
    assert "所有回复只用中文" in [r["content"] for r in effective.json()["rules"]]

    # 按 id 撤销（不经 Bot 页面的全局撤销端点）。
    rule_id = created.json()["rule"]["id"]
    revoked = c.post(
        f"/v1/employees/correction-rules/{rule_id}/revoke",
        json={},
        headers=headers,
    )
    assert revoked.status_code == 200, revoked.text
    effective = c.get(f"/v1/employees/{BOT}/correction-rules", headers=headers)
    assert effective.json()["rules"] == []


def test_unknown_bot_and_unknown_rule_are_404(client):
    c, headers = client
    missing_bot = c.get("/v1/employees/no-such-bot/correction-rules", headers=headers)
    assert missing_bot.status_code == 404, missing_bot.text
    missing_rule = c.post(
        "/v1/employees/correction-rules/rule-nope/revoke",
        json={},
        headers=headers,
    )
    assert missing_rule.status_code == 404, missing_rule.text


def test_add_rule_validation_error_is_400(client):
    c, headers = client
    bad = c.post(
        f"/v1/employees/{BOT}/correction-rules",
        json={"content": ""},
        headers=headers,
    )
    assert bad.status_code in (400, 422), bad.text
