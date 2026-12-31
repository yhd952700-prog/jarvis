"""经营组候选入列（2026-12-21）：合同到期提醒 + 供应商比价薄切片，
及客户跟进跨 Space 负测补齐（已有实现不重造）。

硬线：Space 物理隔离（跨 Space 按不存在）；提醒只进既有巡检通知面、
不外发；比价只算不下单（下单/对外发送恒审批门，本模块无发送路径）。
"""
from __future__ import annotations

import pytest


@pytest.fixture()
def cstore(tmp_path):
    return tmp_path / "contract-expiry.json"


@pytest.fixture()
def sstore(tmp_path):
    return tmp_path / "supplier-offers.json"


def test_contract_expiry_due_window_and_poll_once(cstore):
    from src.ai import contract_expiry as ce

    c = ce.register_contract(
        space_id="sp-a", title="供货框架协议", counterparty="Supplier X",
        expires_on="2027-01-15", lead_days=30, path=cstore)
    assert c["status"] == "active"
    # 提前期外不提醒，窗口内到期
    assert ce.due_contracts(space_id="sp-a", today="2026-12-01",
                            path=cstore) == []
    due = ce.due_contracts(space_id="sp-a", today="2026-12-20",
                           path=cstore)
    assert [d["id"] for d in due] == [c["id"]]
    assert due[0]["days_left"] == 26
    notes = []
    out = ce.poll_expiries(
        today="2026-12-20",
        notifier=lambda eid, t, b: notes.append(eid) or {"ok": True},
        path=cstore)
    assert out == {"due": 1, "notified": 1, "errors": 0}
    assert c["id"] in notes[0]
    # 同一到期日只提醒一次
    out2 = ce.poll_expiries(
        today="2026-12-21",
        notifier=lambda *a: notes.append(a) or {"ok": True},
        path=cstore)
    assert out2["notified"] == 0
    # 已过期仍在 due（days_left 负数），续约后不再 due
    due2 = ce.due_contracts(space_id="sp-a", today="2027-01-20",
                            path=cstore)
    assert due2[0]["days_left"] == -5
    ce.renew_contract(c["id"], space_id="sp-a",
                      expires_on="2028-01-15", path=cstore)
    assert ce.due_contracts(space_id="sp-a", today="2027-01-20",
                            path=cstore) == []


def test_contract_expiry_space_isolation_negative(cstore):
    from src.ai import contract_expiry as ce

    c = ce.register_contract(
        space_id="sp-a", title="保密协议", counterparty="Y",
        expires_on="2027-02-01", lead_days=7, path=cstore)
    assert ce.list_contracts(space_id="sp-b", path=cstore) == []
    assert ce.get_contract(c["id"], space_id="sp-b",
                           path=cstore) is None
    assert ce.due_contracts(space_id="sp-b", today="2027-01-30",
                            path=cstore) == []
    with pytest.raises(ce.ContractExpiryError):
        ce.renew_contract(c["id"], space_id="sp-b",
                          expires_on="2028-02-01", path=cstore)
    with pytest.raises(ce.ContractExpiryError):
        ce.register_contract(space_id="", title="x", counterparty="y",
                             expires_on="2027-01-01", path=cstore)
    with pytest.raises(ce.ContractExpiryError):
        ce.register_contract(space_id="sp-a", title="x",
                             counterparty="y", expires_on="not-a-date",
                             path=cstore)


def test_contract_expiry_no_send_path():
    from pathlib import Path

    src = (Path(__file__).resolve().parents[2]
           / "src/ai/contract_expiry.py").read_text(encoding="utf-8")
    for banned in ("smtplib", "requests.post", "urllib.request.urlopen",
                   "sendmail"):
        assert banned not in src, banned


def test_supplier_compare_ranking_landed_cost(sstore):
    from src.ai import supplier_compare as sc

    sc.record_offer(space_id="sp-a", sku="CUSHION-01",
                    supplier="sup-a", unit_cost="1.39", moq=100,
                    freight_per_unit="0.10", lead_days=15, path=sstore)
    sc.record_offer(space_id="sp-a", sku="CUSHION-01",
                    supplier="sup-b", unit_cost="1.20", moq=1000,
                    freight_per_unit="0.05", lead_days=30, path=sstore)
    sc.record_offer(space_id="sp-a", sku="CUSHION-01",
                    supplier="sup-c", unit_cost="1.30", moq=100,
                    freight_per_unit="0.02", lead_days=10, path=sstore)
    out = sc.compare(space_id="sp-a", sku="CUSHION-01", qty=500,
                     path=sstore)
    # sup-b 起订量不满足 qty=500，标 ineligible 不参与最优
    rows = {r["supplier"]: r for r in out["rows"]}
    assert rows["sup-b"]["eligible"] is False
    assert rows["sup-a"]["landed_unit_cost"] == "1.4900"
    assert rows["sup-c"]["landed_unit_cost"] == "1.3200"
    assert out["best"]["supplier"] == "sup-c"
    assert out["best"]["total_cost"] == "660.00"
    assert out["order_placed"] is False
    # qty 够时 sup-b 到岸最低
    out2 = sc.compare(space_id="sp-a", sku="CUSHION-01", qty=2000,
                      path=sstore)
    assert out2["best"]["supplier"] == "sup-b"


def test_supplier_compare_space_isolation_negative(sstore):
    from src.ai import supplier_compare as sc

    sc.record_offer(space_id="sp-a", sku="SKU-1", supplier="sup-a",
                    unit_cost="2.00", moq=10, path=sstore)
    out = sc.compare(space_id="sp-b", sku="SKU-1", qty=100, path=sstore)
    assert out["rows"] == [] and out["best"] is None
    assert sc.list_offers(space_id="sp-b", path=sstore) == []
    with pytest.raises(sc.SupplierCompareError):
        sc.record_offer(space_id="", sku="SKU-1", supplier="x",
                        unit_cost="1", path=sstore)
    with pytest.raises(sc.SupplierCompareError):
        sc.record_offer(space_id="sp-a", sku="SKU-1", supplier="x",
                        unit_cost="-1", path=sstore)
    with pytest.raises(sc.SupplierCompareError):
        sc.compare(space_id="sp-a", sku="SKU-1", qty=0, path=sstore)


def test_followup_cross_space_mutation_negative(tmp_path):
    """客户跟进已有实现补负测：跨 Space 改期/改价/审批同步按不存在。"""
    from src.ai import external_requests as er

    store = tmp_path / "external-requests.json"
    er.configure_profile(
        space_id="sp-a", name="a",
        catalog=[{"sku": "SVC-1", "name": "Consulting",
                  "keywords": ["consulting"], "unit_cost": "40",
                  "list_price": "100", "moq": 1, "unit": "hour"}],
        path=store)
    r = er.register_request(
        space_id="sp-a",
        raw_text="We need 10 consulting hours. G <g@example.com>",
        path=store)
    with pytest.raises(er.ExternalRequestError):
        er.reschedule_followup(r["id"], space_id="sp-b",
                               due_at=0, path=store)
    with pytest.raises(er.ExternalRequestError):
        er.update_draft_price(r["id"], space_id="sp-b", sku="SVC-1",
                              unit_price="90", path=store)
    with pytest.raises(er.ExternalRequestError):
        er.sync_approval_status(
            r["id"], space_id="sp-b",
            approval_lookup=lambda aid: "approved", path=store)
    # 本 Space 状态未被跨 Space 操作污染
    assert er.get_request(r["id"], space_id="sp-a",
                          path=store)["status"] == "drafted"


def test_patrol_hook_counts_contract_expiry():
    """巡检链挂点：contract_poll 注入时报告带 contract_expiry 计数。"""
    import asyncio

    from src.ai.bot_patrol import run_patrol_once

    async def _run():
        return await run_patrol_once(
            pumps={}, queue=object(), estop_fn=lambda: False,
            notifier=lambda *a, **k: {"status": "sent"},
            anomaly_notifier=lambda *a, **k: {"status": "sent"},
            probation_lookup=lambda bot_id: "promoted",
            goals=[], radar_scan=lambda **k: {},
            rss_poll=lambda **k: {},
            external_poll=lambda **k: {"due": 0, "notified": 0,
                                       "errors": 0},
            contract_poll=lambda **k: {"due": 1, "notified": 1,
                                       "errors": 0})

    report = asyncio.run(_run())
    assert report["contract_expiry"] == {
        "due": 1, "notified": 1, "errors": 0}
