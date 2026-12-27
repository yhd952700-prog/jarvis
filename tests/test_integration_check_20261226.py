"""integration-check 2026-12-26 守卫：集成框架层残留。

enterprise/crm/jira/zendesk/salesforce/bulk 适配器本体归各自
权威不重做；本批查 registry/approval_gate/base_adapter
config+status+probe 框架面形状与假值开闸。
"""
from __future__ import annotations

import pytest

from src.common.integration_value import adapter_name_or_none
from src.integrations.approval_gate import (
    ApprovalRequiredError,
    WriteApprovalGate,
    approval_context,
    current_approval_id,
)
from src.integrations.base_adapter import (
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationStatus,
)
from src.integrations.registry import IntegrationRegistry


class _Fake(BaseIntegrationAdapter):
    def connect(self):
        return "false"

    def disconnect(self):
        return "false"

    def is_connected(self):
        return "false"

    def get_status(self):
        return IntegrationStatus(
            name=["x"], status="connected", is_connected="false",
            uptime_seconds=-1, requests_sent="3", errors_count=-2,
            rate_limit_hit_count=True,
            last_error="token=SECRET123456789",
            last_request_at=float("inf"), extra={"token": "SECRET"})


def _fake(name="x"):
    return _Fake(IntegrationConfig(name=name,
                                   base_url="https://e.example"))


def test_registry_name_and_class_shapes():
    r = IntegrationRegistry()
    assert adapter_name_or_none(["x"]) is None
    assert adapter_name_or_none(" x ") == "x"
    with pytest.raises(ValueError):
        r.register_adapter_class(["x"], _Fake)
    with pytest.raises(ValueError):
        r.register_adapter_class("bad", 42)
    with pytest.raises(ValueError):
        r.register_adapter_class("  ", _Fake)
    with pytest.raises(KeyError):
        r.get(["x"])
    assert r.get_or_none(["x"]) is None
    assert (["x"] in r) is False
    assert r.unregister(["x"]) is False
    assert r.health_check(["x"]) is False


def test_registry_false_values_not_success():
    r = IntegrationRegistry()
    meta = {"a": {"b": 1}}
    r.register(_fake(), metadata=meta)
    meta["a"]["b"] = 99  # 别名毒化不进注册表
    assert r._adapters["x"].metadata == {"a": {"b": 1}}
    assert r.list_connected() == []
    assert r.connect_all() == {"x": False}
    assert r.disconnect_all() == {"x": False}
    assert r.health_check("x") is False
    report = r.health_check_all()
    assert report.connected_count == 0
    st = report.adapter_statuses["x"]
    assert st.name == "x"
    assert st.status is ConnectionStatus.ERROR
    assert st.is_connected is False
    assert st.uptime_seconds == 0.0
    assert st.requests_sent == 0 and st.errors_count == 0
    assert "SECRET123456789" not in (st.last_error or "")
    assert st.extra.get("token") == "[REDACTED]"


def test_registry_auto_connect_and_disconnect_flags():
    r = IntegrationRegistry()
    r.register_adapter_class("fake", _Fake)
    cfg = IntegrationConfig(name="y", base_url="https://e.example")
    calls = []
    orig = _Fake.connect
    _Fake.connect = lambda self: calls.append(1) or True
    try:
        r.create_and_register("fake", cfg, auto_connect="false")
    finally:
        _Fake.connect = orig
    assert calls == []
    # disconnect="false" 不断开但仍注销
    disc = []
    orig_d = _Fake.disconnect
    _Fake.disconnect = lambda self: disc.append(1) or True
    try:
        assert r.unregister("y", disconnect="false") is True
    finally:
        _Fake.disconnect = orig_d
    assert disc == []


def test_approval_gate_shapes_fail_closed():
    for checker in (lambda aid: ["approved"],
                    lambda aid: "approved"):
        g = WriteApprovalGate(checker=checker)
        with pytest.raises(ApprovalRequiredError):
            g.require(["op"], ["aid"])
    g = WriteApprovalGate(consumer=lambda op, aid: ["denied"])
    with pytest.raises(ApprovalRequiredError):
        g.require("op", "aid")
    g = WriteApprovalGate(checker=lambda aid: "approved")
    g.require(" op ", " aid ")
    assert g.audit_trail[-1]["operation"] == "op"
    assert g.audit_trail[-1]["approval_id"] == "aid"
    with approval_context(["aid"]):
        assert current_approval_id() is None
    with approval_context(" aid "):
        assert current_approval_id() == "aid"


def test_approval_gate_audit_bounded_and_redacted():
    def boom(aid):
        raise RuntimeError("token=SECRET123456789 " + "x" * 5000)
    g = WriteApprovalGate(checker=boom)
    for _ in range(5):
        with pytest.raises(ApprovalRequiredError):
            g.require("op", "aid")
    assert "SECRET123456789" not in g.audit_trail[-1]["detail"]
    assert len(g.audit_trail[-1]["detail"]) <= 500


def test_config_shapes_judged():
    with pytest.raises(ValueError):
        IntegrationConfig(name=["x"], base_url="https://e.example")
    with pytest.raises(ValueError):
        IntegrationConfig(name="x", base_url=123)
    with pytest.raises(ValueError):
        IntegrationConfig(name="x", base_url="https://e.example",
                          api_key=["k"])
    cfg = IntegrationConfig(
        name=" x ", base_url=" https://e.example ",
        auth_type="api_key", api_key=" k ", timeout="x",
        max_retries=-5, extra="abc")
    assert cfg.name == "x"
    assert cfg.base_url == "https://e.example"
    assert cfg.auth_type is AuthType.API_KEY
    assert cfg.api_key == "k"
    assert cfg.timeout == 30 and cfg.max_retries == 3
    assert cfg.extra == {}
    with pytest.raises(ValueError):
        IntegrationConfig(name="x", base_url="https://e.example",
                          auth_type="bogus")


def test_probe_false_values_not_healthy():
    class _P(_Fake):
        _probe_truthy_key = "ok"
        _probe_args = ("GET", "/me")

        def _api_call(self, *a, **k):
            return {"ok": "false"}

    p = _P(IntegrationConfig(name="p", base_url="https://e.example"))
    p._status = ConnectionStatus.CONNECTED
    assert p.test_connection() is False

    class _Q(_Fake):
        _probe_key = "id"
        _probe_args = ("GET", "/me")

        def _api_call(self, *a, **k):
            return {"id": None}

    q = _Q(IntegrationConfig(name="q", base_url="https://e.example"))
    q._status = ConnectionStatus.CONNECTED
    assert q.test_connection() is False
