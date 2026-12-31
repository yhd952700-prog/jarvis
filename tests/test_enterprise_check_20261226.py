"""enterprise-check 2026-12-26 守卫：企业应用生产面残留。

hubspot/jira/zendesk 本体归各自权威不重做；本批查生产面
分流/守卫/出参/异常映射/网关模型形状。
"""
from __future__ import annotations

import json

import pytest

from src.common.enterprise_value import ent_plain
from src.integrations import enterprise_apps as apps
from src.integrations.base_adapter import IntegrationError


class _Fake:
    def connect(self):
        return True

    def get_status(self):
        class _S:
            extra = {"hub_id": 42, "token": "SECRET", "base_url": "https://u:p@h/"}
        return _S()

    def search_issues(self, jql, max_results=20):
        class _R:
            issues = []
            total = "7"
        return _R()

    def list_contacts(self, limit=20):
        return [], {"bad": 1}, "false"

    def search_contacts(self, query, limit=20):
        return [{"email": query}]

    def list_tickets(self, page_size=20):
        return [], -3, "2"

    def search_tickets(self, query, page_size=20):
        return [{"subject": query}]


def _fake(monkeypatch):
    monkeypatch.setattr(apps, "_adapter", lambda *a, **k: _Fake())


def test_service_whitespace_normalized_before_branch(monkeypatch):
    _fake(monkeypatch)
    out = apps.list_items(" jira ", "", "u@e.com", "tok")
    assert out["service"] == "jira"
    assert out["total"] == 0  # 字符串 total 清洗读 0，不骑行
    out = apps.test_connection(" hubspot ", "", "", "tok")
    assert out["service"] == "hubspot"
    assert out["detail"]["token"] == "[REDACTED]"
    assert "u:p@" not in out["detail"]["base_url"]


def test_base_url_query_fragment_rejected():
    for url in ("https://example.com/?x=1", "https://example.com/#f",
                "http://127.0.0.1:9/?a=b"):
        with pytest.raises(apps.EnterpriseAppError) as ei:
            apps._guard_base_url(url, True)
        assert ei.value.kind == "config_error"


def test_query_really_searches_hubspot_zendesk(monkeypatch):
    _fake(monkeypatch)
    out = apps.list_items("hubspot", "", "", "tok", query="alice")
    assert out["items"] == [{"email": "alice"}]
    out = apps.list_items("zendesk", "", "u@e.com", "tok", query="urgent")
    assert out["items"] == [{"subject": "urgent"}]
    assert out["total"] == 1


def test_list_meta_cleaned(monkeypatch):
    _fake(monkeypatch)
    out = apps.list_items("hubspot", "", "", "tok")
    assert out["next_cursor"] is None
    assert out["has_more"] is False
    out = apps.list_items("zendesk", "", "u@e.com", "tok")
    assert out["total"] == 0 and out["pages"] == 0


def test_connect_false_not_claimed_connected(monkeypatch):
    class _No(_Fake):
        def connect(self):
            return False
    monkeypatch.setattr(apps, "_adapter", lambda *a, **k: _No())
    with pytest.raises(apps.EnterpriseAppError) as ei:
        apps.test_connection("hubspot", "", "", "tok")
    assert ei.value.kind == "upstream_error"


def test_run_maps_and_redacts():
    for exc, kind in ((OSError("net SECRET"), "network_error"),
                      (TimeoutError("t"), "network_error"),
                      (TypeError("boom"), "upstream_error"),
                      (AttributeError("x"), "upstream_error")):
        with pytest.raises(apps.EnterpriseAppError) as ei:
            apps._run(lambda e=exc: (_ for _ in ()).throw(e))
        assert ei.value.kind == kind
        assert "SECRET" not in str(ei.value)
    with pytest.raises(apps.EnterpriseAppError) as ei:
        apps._run(lambda: (_ for _ in ()).throw(
            IntegrationError("failed token=SECRET123 https://u:pass@h/")))
    assert "SECRET123" not in str(ei.value)
    assert "u:pass@" not in str(ei.value)


def test_ent_plain_json_safe():
    out = ent_plain({"a": 10 ** 5000, float("nan"): 1, "b": 10 ** 100})
    assert out == {"a": None, "b": None}
    json.dumps(out)
    import datetime
    import decimal
    out = ent_plain({"d": datetime.datetime(2026, 12, 26),
                     "dec": decimal.Decimal("1.50")})
    assert out["d"].startswith("2026-12-26")
    assert out["dec"] == "1.50"
    assert ent_plain({"password": "x", "nested": {"api_key": "y"}}) == {
        "password": "[REDACTED]", "nested": {"api_key": "[REDACTED]"}}


def test_credential_and_irrelevant_fields_rejected(monkeypatch):
    # token 带空白/格式字符：构造期拒绝，零网络
    for tok in ("a b", "a\u202eb", "a\u200bb"):
        with pytest.raises(apps.EnterpriseAppError) as ei:
            apps.test_connection("hubspot", "http://127.0.0.1:9", "",
                                 tok, allow_private=True)
        assert ei.value.kind == "config_error"
    # HubSpot 不用 username：填了诚实拒绝，不静默忽略
    with pytest.raises(apps.EnterpriseAppError):
        apps.test_connection("hubspot", "http://127.0.0.1:9", "someone",
                             "tok", allow_private=True)
    # 无关字段填了拒绝（适配器构造前）
    monkeypatch.setattr(
        apps, "_adapter",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("called")))
    with pytest.raises(apps.EnterpriseAppError):
        apps.create_item("hubspot", "", "", "tok", title="Bob",
                         email="b@e.com", project_key="PROJ")
    with pytest.raises(apps.EnterpriseAppError):
        apps.create_item("zendesk", "", "u@e.com", "tok", title="t",
                         email="b@e.com")
    with pytest.raises(apps.EnterpriseAppError):
        apps.create_item("jira", "", "u@e.com", "tok", title="t",
                         project_key="P", email="b@e.com")


def test_dns_garbage_is_network_error(monkeypatch):
    monkeypatch.setattr(
        apps.socket, "getaddrinfo",
        lambda *a, **k: [(2, 1, 6, "", ("999.1.1.1", 0))])
    with pytest.raises(apps.EnterpriseAppError) as ei:
        apps._guard_base_url("https://example.com/", False)
    assert ei.value.kind == "network_error"


def test_gateway_model_shapes():
    from pydantic import ValidationError

    from src.gateway.enterprise_apps_api import AppConnIn, AppCreateIn
    with pytest.raises(ValidationError):
        AppConnIn(space_id=" s\n1 ", service="jira", token="tok")
    with pytest.raises(ValidationError):
        AppConnIn(space_id="s", service="jira", token="a b")
    with pytest.raises(ValidationError):
        AppCreateIn(space_id="s", service="jira", token="tok", title="  ")
    ok = AppCreateIn(space_id=" s ", service="jira", token=" tok ",
                     title=" t ", approval_id="   ")
    assert ok.space_id == "s" and ok.token == "tok" and ok.title == "t"
    assert ok.approval_id is None
