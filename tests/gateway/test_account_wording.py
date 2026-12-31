"""账号体系面向用户文案：不得泄露层级/角色结构词。

产品反馈：``403 ACCOUNT_SELF_REGISTER_DISABLED`` 的说明写着"管理员已关闭
自助注册"，而"管理员"正是子账号视角不应出现的词。这里用真实 HTTP 走一遍
自助注册与成员可见的拒绝路径，把所有 ``detail`` / ``notice`` / ``message``
捞出来做禁用词断言；扫到任一条就失败。
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from src.gateway.display import ACCOUNT_HIERARCHY_WORDS, machine_fragments
from src.gateway.identity import _registry_report
from src.gateway.main import get_app
from tests.auth_fixture import ensure_test_principal, self_register_response

#: 响应里可能承载"给用户看的话"的键。
_USER_TEXT_KEYS = ("detail", "notice", "message", "user_message", "hint")


def _user_texts(value) -> list[str]:
    texts: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in _USER_TEXT_KEYS and isinstance(item, str):
                texts.append(item)
            texts.extend(_user_texts(item))
    elif isinstance(value, list):
        for item in value:
            texts.extend(_user_texts(item))
    return texts


def _assert_neutral(body) -> None:
    hits = [
        (word, text)
        for text in _user_texts(body)
        for word in ACCOUNT_HIERARCHY_WORDS
        if word in text
    ]
    assert not hits, f"用户可见文案出现层级词：{hits}"


@pytest.fixture()
def _isolate(tmp_path, monkeypatch):
    """身份库/凭据/开关都落到临时目录，绝不碰真实数据。"""
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE", str(tmp_path / "identities.json"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY", "wording-test-key")
    monkeypatch.setenv("JARVIS_AUTH_SECRETS_FILE", str(tmp_path / "auth_secrets.json"))
    monkeypatch.setenv("JARVIS_ACCOUNT_SETTINGS_FILE", str(tmp_path / "account_settings.json"))
    monkeypatch.setenv("JARVIS_ALERTS_STORE_PATH", str(tmp_path / "alerts.json"))
    yield


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_account_user_text_has_no_hierarchy_words(_isolate):
    app = get_app()
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        # 1) 注册/自助注册/开关路由已删（批2）：404 文案同样必须中性。
        for method, path, payload in [
            ("post", "/v1/accounts/self-register",
             {"principal": "early", "password": "earlypass123"}),
            ("post", "/v1/accounts/register",
             {"principal": "root1", "password": "rootpass123"}),
            ("patch", "/v1/accounts/self-registration", {"allow": False}),
            ("get", "/v1/accounts/self-registration", None),
        ]:
            response = getattr(client, method)(
                path, **({"json": payload} if payload is not None else {})
            )
            # 单段已删路径被 GET /{principal} 模式吞成 405；GET
            # self-registration 无令牌先过鉴权门 401。都不是可用入口。
            assert response.status_code in (401, 404, 405), (path, response.text)
            _assert_neutral(response.json())

        # 2) 根 + 自助成员由夹具经身份内核建（最小权限语义不变）。
        root_body = ensure_test_principal("root1", "rootpass123")
        _assert_neutral(root_body)
        member_body = self_register_response(
            principal="self1", password="selfpass123"
        ).json()
        _assert_neutral(member_body)
        member = _bearer(member_body["access_token"])

        # 3) 成员可见的拒绝路径：建号、开关、跨主体读、审计
        member_denials = [
            ("post", "/v1/accounts", {"json": {"principal": "child1"}}),
            ("patch", "/v1/accounts/self-registration", {"json": {"allow": True}}),
            ("get", "/v1/owner/members/root1", {}),
            ("get", "/v1/audit/events?principal=root1", {}),
        ]
        for method, path, kwargs in member_denials:
            response = getattr(client, method)(path, headers=member, **kwargs)
            assert response.status_code in (404, 405), (path, response.status_code, response.text)
            _assert_neutral(response.json())

        # 4) 成员自己的账号详情（正常响应）同样不带结构词
        response = client.get("/v1/owner/members/self1", headers=member)
        assert response.status_code == 200, response.text
        _assert_neutral(response.json())


_POSITION_FIELDS = ("parent_account_id", "path", "depth")


def test_auth_responses_do_not_expose_account_position(_isolate):
    """令牌签发 / 自述只回答"是不是根"，不下发被谁创建、在第几层。

    登录/激活 HTTP 路由已删；令牌由夹具经 issue_token_for 真实签发，
    形状与旧登录响应一致，位置字段同样不得出现。
    """
    app = get_app()
    with TestClient(app) as client:
        root_body = ensure_test_principal("root1", "rootpass123")
        child_body = ensure_test_principal("child1", "childpass123")
        child = _bearer(child_body["access_token"])

        assert root_body["is_root"] is True
        assert child_body["is_root"] is False
        for body in (root_body, child_body):
            for field in _POSITION_FIELDS:
                assert field not in body, (field, body)

        me = client.get("/v1/auth/me", headers=child)
        assert me.status_code == 200, me.text
        assert me.json()["is_root"] is False
        for field in _POSITION_FIELDS:
            assert field not in me.json(), (field, me.text)


def test_registry_warnings_are_plain_chinese_when_integrity_key_is_unset() -> None:
    """首启未配置完整性密钥时，身份页拿到的警告必须是给人看的话。

    真实证据（2026-11-07，临时数据目录 + TestClient，未设置
    ``JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY``）：旧实现返回的 warnings 里含
    环境变量名、绝对路径、``fail-closed`` / ``HC-11`` 代号和登记脚本路径；
    控制台又会把"整段英文"替换成与密钥无关的权限串说明，等于对用户说了
    一句错话。这里直接盯住后端产出，任何机器串都算回归。
    """

    class _Manager:
        def describe_identity_namespaces(self):
            return {
                "store": {
                    "backend": "file",
                    # 中文用户名 + 空格路径，正是本轮回测的目标环境。
                    "location": r"C:\Users\张三\AppData\Local\Jarvis AI OS\config\human_identities.json",
                    "configured": True,
                },
                "registry_integrity": {
                    "integrity_enforced": False,
                    "integrity_key_env": "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY",
                    "last_load": {"admitted": 0, "rejected": ["alice"]},
                },
                "registry_refusals": [
                    "Traceback (most recent call last): "
                    "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY is unset"
                ],
            }

    registry, warnings = _registry_report(_Manager())

    assert registry["integrity_enforced"] is False
    assert len(warnings) == 3
    joined = "".join(warnings)
    forbidden = (
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY",
        "fail-closed",
        "HC-11",
        "U6",
        "scripts/register_human_identity.py",
        "Traceback",
        "\\",
        "/",
    )
    for fragment in forbidden:
        assert fragment not in joined, (fragment, joined)
    assert machine_fragments(joined) == []
    assert not [word for word in ACCOUNT_HIERARCHY_WORDS if word in joined]
    # 除账号名本身外不应出现英文（不能夹带实现细节）。
    assert set(re.findall(r"[A-Za-z]{4,}", joined)) == {"alice"}
    assert "alice" in joined
