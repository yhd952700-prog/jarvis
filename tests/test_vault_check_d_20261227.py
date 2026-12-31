"""vault-check-d 守卫：gateway/vault 取用残留形状判定。"""
from unittest.mock import patch

import pytest

import src.gateway.vault as v

ENTRY = {"id": "e1", "type": "login", "label": "L",
         "fields": {"username": "u", "password": "p"},
         "created_at": "t", "updated_at": "t"}


class _Store:
    def get(self, k):
        return None


class _Svc:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.calls = []

    def list_approval_requests(self, **kw):
        return self.rows

    def reconcile_expired_claims(self):
        pass

    def create_approval_request(self, **kw):
        self.calls.append(kw)
        return {"request_id": "r2"}


def _ctx(svc):
    return patch.multiple(
        v, _get_store=lambda: _Store(),
        _load_entry=lambda s, i: dict(ENTRY),
        _locked_value=lambda s: False,
        _approval_service=lambda: svc,
        _agent_space_id=lambda a: "",
        _audit=lambda *a, **k: None)


def test_preflight_fields_shapes():
    svc = _Svc([{"resource": "vault/entry/e1", "space_id": "",
                 "request_id": "r1", "expires_at": "2999-01-01T00:00:00Z"}])
    with _ctx(svc), patch("src.common.expiry.iso_expired", lambda x: False):
        # 裸串是一个字段，绝不逐字拆
        assert v.preflight_bot_use("e1", "a", fields="password") is None
        # 垃圾字段 fail-closed 不崩
        assert v.preflight_bot_use("e1", "a", fields=[{"x": 1}]) \
            == "vault_field_not_found"
        assert v.preflight_bot_use("e1", "a", fields={"password": 1}) \
            == "vault_field_not_found"


def test_garbage_approval_rows_no_crash():
    svc = _Svc(["garbage", None, 42,
                {"resource": "vault/entry/e1",
                 "space_id": {"api_key": "SECRET"}, "request_id": "r1",
                 "consumed_at": "t"}])
    with _ctx(svc):
        assert v.preflight_bot_use("e1", "a") == "vault_use_not_approved"
        assert v.active_use_claim("e1", "a") is None


def test_request_container_agent_purpose_actor():
    svc = _Svc()
    with _ctx(svc):
        with pytest.raises(PermissionError):
            v.request_entry_use_internal("e1", {"api_key": "SECRET"})
        out = v.request_entry_use_internal(
            "e1", "a", purpose={"x": 1}, actor={"api_key": "S2"})
        assert out["status"] == "pending_approval"
        assert "SECRET" not in str(svc.calls) and "S2" not in str(svc.calls)
        v.request_entry_use_internal("e1", "a", purpose="x" * 100000)
        assert len(svc.calls[-1]["detail"]) < 2000


def test_agent_space_container_and_strength_bound():
    import src.workbench.store as ws

    class BotStore:
        def get_bot_unscoped(self, a):
            return {"space_id": {"api_key": "SECRET"}}

    with patch.object(ws, "get_workbench_store", lambda: BotStore()):
        assert v._agent_space_id("a") == ""
    assert v.password_strength("Aa1!" * 30000)["length"] <= 4096
    with pytest.raises(Exception):
        v.PasswordStrengthRequest.model_validate({"password": "x" * 5000})
