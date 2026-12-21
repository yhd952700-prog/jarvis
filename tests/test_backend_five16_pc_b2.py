"""PC B2（backend-five16 分片 C）：evaluate 建单透传 resource。

登记表 §6 B2 二选一裁定：透传 resource（不保持通用单语义）。
理由：evaluate 已收到 resource，静默丢弃会把资源绑单降格为
通用单——批准可被通用消费偷走、且聚合 space 语义与实际资源
脱钩。透传后 space 由 B1 单点回填（resolve_bot_space 唯一
绑定真相）解析，消费/认领既有 resource+space 全等匹配不变，
不新造账本/判定。N5 负测：绑单全等消费成立、通用/错资源/
错 Space 消费零命中。
"""
from __future__ import annotations

import pytest

from src.company_space import CompanySpaceStore, _reset_company_space_store
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db = tmp_path / "company_space.db"
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(db))
    _reset_company_space_store()
    store = CompanySpaceStore(str(db))
    company = store.create_company("Acme", owner="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.close()
    _reset_company_space_store()
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "pc.db")),
        agent_exists=lambda agent_id: True)
    svc.grant_all("bot-a", confirm=True)
    svc.set_agent_approval("bot-a", mode="auto_all")
    svc.grant_all("bot-free", confirm=True)
    svc.set_agent_approval("bot-free", mode="auto_all")
    yield {"svc": svc, "space_id": company["space_id"]}
    _reset_company_space_store()


def _evaluate_payment(svc, agent_id, resource=None):
    return svc.evaluate(
        agent_id, "data_management", "modify",
        operation_type="payment", resource=resource,
        create_request=True, title="支付供应商货款")


def test_b2_evaluate_passes_resource_and_b1_resolves_space(env):
    svc, space_id = env["svc"], env["space_id"]
    r = _evaluate_payment(svc, "bot-a", resource="vault/entry/9")
    assert r["requires_approval"] is True
    req = r["approval_request"]
    assert req["resource"] == "vault/entry/9"
    assert req["space_id"] == space_id
    svc.decide_approval_request(req["request_id"], True,
                                decided_by="hughes")
    # 通用消费偷不走绑单；错资源/错 Space 零命中（零副作用）。
    assert svc.consume_approved_request(
        "bot-a", "data_management", "modify", "payment") is None
    assert svc.consume_approved_request(
        "bot-a", "data_management", "modify", "payment",
        resource="vault/entry/other", space_id=space_id) is None
    assert svc.consume_approved_request(
        "bot-a", "data_management", "modify", "payment",
        resource="vault/entry/9", space_id="space-other") is None
    # resource+space 全等消费成立且只消费一次。
    consumed = svc.consume_approved_request(
        "bot-a", "data_management", "modify", "payment",
        resource="vault/entry/9", space_id=space_id)
    assert consumed is not None
    assert consumed["request_id"] == req["request_id"]
    assert svc.consume_approved_request(
        "bot-a", "data_management", "modify", "payment",
        resource="vault/entry/9", space_id=space_id) is None


def test_b2_evaluate_without_resource_stays_generic(env):
    svc, space_id = env["svc"], env["space_id"]
    r = _evaluate_payment(svc, "bot-a")
    req = r["approval_request"]
    assert req["resource"] is None
    assert req["space_id"] == space_id  # B1 回填不变
    svc.decide_approval_request(req["request_id"], True,
                                decided_by="hughes")
    consumed = svc.consume_approved_request(
        "bot-a", "data_management", "modify", "payment")
    assert consumed is not None
    assert consumed["request_id"] == req["request_id"]


def test_b2_unbound_bot_resource_keeps_legacy_space_marker(env):
    svc = env["svc"]
    r = _evaluate_payment(svc, "bot-free", resource="vault/entry/10")
    req = r["approval_request"]
    assert req["resource"] == "vault/entry/10"
    assert req["space_id"] == ""  # 无绑定不伪造归属（B1 既有标记）
    svc.decide_approval_request(req["request_id"], True,
                                decided_by="hughes")
    assert svc.consume_approved_request(
        "bot-free", "data_management", "modify", "payment",
        resource="vault/entry/10", space_id=env["space_id"]) is None
    consumed = svc.consume_approved_request(
        "bot-free", "data_management", "modify", "payment",
        resource="vault/entry/10")
    assert consumed is not None
    assert consumed["request_id"] == req["request_id"]
