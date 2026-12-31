"""能力残留 C 片（2026-12-25）：LOO 敏感性 / 删除语义 / ready 门。

红证（修复前）：单日历史突增污染基线掩盖最近一日突增（漏报）；
无效日期串被当花费日；残留未覆盖删除类别仍宣称不可恢复；
retained 嵌套内容进回执；tier/claim 与残留不一致的回执验证
通过；profile 缺失/目录行消失/毛利不可复核时仍 ready_to_send。
"""
from __future__ import annotations

import datetime
import json
import os
import shutil

import pytest

from src.ai import external_requests as er
from src.ai.cost_anomaly import scan_cost_anomaly
from src.reliability.deletion_proof import (
    issue_deletion_proof,
    verify_deletion_proof,
)


@pytest.fixture
def ts_cores(monkeypatch):
    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    import src.dual_engine.cost_anomaly as ca
    import src.dual_engine.deletion_proof as dp

    monkeypatch.setattr(ca, "default_client", lambda: ca.oneshot_client())
    monkeypatch.setattr(dp, "default_client", lambda: dp.oneshot_client())


def _rows(bot, costs):
    return [
        {"actor": bot, "created_at": f"2026-12-{i + 1:02d}T00:00:00",
         "cost": cost}
        for i, cost in enumerate(costs)
    ]


# --- 成本异常 leave-one-out -------------------------------------------

def test_single_baseline_spike_must_not_mask_last_day(ts_cores):
    # 28 天 $1 + 历史单日 $100 污染 mean/std：最近一日 $20（20x
    # 中位）全样本 z=0.82 漏报。移除基线内自身 outlier 的单日
    # 后复判必须报 anomaly，并标明判定依据。
    report = scan_cost_anomaly(
        _rows("bot-a", [1.0] * 28 + [100.0, 20.0]),
        today=datetime.date(2026, 12, 30))
    assert [a["bot_id"] for a in report["anomalies"]] == ["bot-a"]
    assert report["anomalies"][0]["judgement_basis"] == (
        "leave_one_out_baseline_outlier")
    assert report["bots"][0]["tier"] == "anomaly"


def test_loo_must_not_cherry_pick_non_outlier_day(ts_cores):
    # 全样本 z=1.93 normal；任意删一日（低日 1.8）可凑 z=2.01，
    # 但基线内无自身 outlier 日——不得靠挑删制造误报。
    series = [4.6, 7.0, 4.3, 8.9, 8.0, 7.6, 1.8, 7.0, 2.0, 2.5,
              8.6, 4.3, 7.6, 5.2, 3.8, 8.6, 6.5, 6.2, 6.8, 10.9]
    report = scan_cost_anomaly(_rows("bot-a", series))
    assert report["anomalies"] == []
    assert report["bots"][0]["tier"] == "normal"


def test_invalid_day_rows_unattributed_not_series_days(ts_cores):
    rows = _rows("bot-a", [1.0] * 7) + [
        {"actor": "bot-a", "created_at": "2026-99-99T00:00:00",
         "cost": 999.0},
        {"actor": "bot-a", "created_at": "not-a-date!!", "cost": 999.0},
        {"actor": {"id": "bot-a"}, "created_at": "2026-12-07T00:00:00",
         "cost": 999.0},
    ]
    report = scan_cost_anomaly(rows)
    assert report["unattributed_rows"] == 3
    assert report["bots"][0]["days"] == 7
    assert report["bots"][0]["last_day_cost"] == 1.0
    assert report["tier"] == "degraded"


# --- 删除证明语义残留 ---------------------------------------------------

class _Event:
    def __init__(self, event_id, event_hash):
        self.event_id = event_id
        self.event_hash = event_hash


def _fake_audit():
    store = {}

    def log(event_type, principal, scope, outcome, details=None,
            correlation_id=None):
        event = _Event(f"ev-{len(store) + 1}", f"hash-{len(store) + 1}")
        store[event.event_id] = {
            "event_id": event.event_id,
            "event_hash": event.event_hash,
            "details": dict(details or {}),
        }
        return event

    return store, log


def test_residual_must_cover_deleted_categories(ts_cores):
    _store, log = _fake_audit()
    # 删了 memories 却只复核 conversations 残留：不得宣称不可恢复，
    # 签发即拒绝（fail-closed），不发误导回执。
    with pytest.raises(ValueError, match="residual"):
        issue_deletion_proof(
            source="account_erasure", actor="alice",
            counts={"memories": 3}, residual={"conversations": 0},
            audit_log=log)


def test_retained_scalar_notes_only_and_claim_scope(ts_cores):
    store, log = _fake_audit()
    with pytest.raises(ValueError, match="retained"):
        issue_deletion_proof(
            source="account_erasure", actor="alice",
            counts={"memories": 3}, residual={"memories": 0},
            retained={"workspace_files": {"content": "被删内容本身"}},
            audit_log=log)
    proof = issue_deletion_proof(
        source="account_erasure", actor="alice", principal="alice",
        counts={"memories": 3}, residual={"memories": 0},
        retained={"workspace_files": "工作区文件保留",
                  "exported_backups": "导出备份不在擦除范围"},
        audit_log=log)
    # claim 只覆盖已复核残留类别；retained 在位必须显式可见，
    # 读 claim 的消费者不得误读为全部数据不可恢复。
    assert proof["irrecoverable_claim"] is True
    assert proof["irrecoverable_claim_scope"] == (
        "residual_checked_categories_only")
    assert proof["retained_categories"] == [
        "exported_backups", "workspace_files"]
    ok = verify_deletion_proof(proof, audit_get=store.get)
    assert ok["ok"] is True
    assert ok["retained_present"] is True
    assert ok["irrecoverable_claim_scope"] == (
        "residual_checked_categories_only")


def test_verify_rejects_tier_claim_inconsistent_with_residual(ts_cores):
    store, log = _fake_audit()
    proof = issue_deletion_proof(
        source="account_erasure", actor="alice",
        counts={"memories": 3}, residual={"memories": 2},
        audit_log=log)
    assert proof["tier"] == "residual_present"
    # 签发方 bug/伪造：tier+claim 改成 residual_zero 且摘要与
    # 审计摘要同步改对——验证仍须因与残留事实不一致而拒绝。
    from src.reliability.deletion_proof import _digest

    forged = dict(proof, tier="residual_zero", irrecoverable_claim=True)
    forged["digest"] = _digest({
        k: v for k, v in forged.items()
        if k not in ("digest", "audit_event_id", "audit_event_hash")})
    store[proof["audit_event_id"]]["details"]["digest"] = forged["digest"]
    verdict = verify_deletion_proof(forged, audit_get=store.get)
    assert verdict["ok"] is False
    assert "tier_claim_mismatch" in verdict["reasons"]
    assert verdict["irrecoverable_claim"] is False


# --- ready_to_send 门 fail-closed ---------------------------------------

CAT = [{"sku": "A", "name": "Widget", "keywords": ["widget"],
        "unit_cost": "40", "list_price": "100", "moq": 10,
        "unit": "pc"}]


@pytest.fixture()
def ext_store(tmp_path):
    path = tmp_path / "ext.json"
    er.configure_profile(space_id="sp", name="t", catalog=CAT,
                         floor_margin="0.25", path=path)
    return path


def _pending(ext_store):
    req = er.register_request(
        space_id="sp", raw_text="widget 100 pcs, a@b.com", path=ext_store)
    er.request_send_approval(
        req["id"], space_id="sp", card_creator=lambda r: "apr1",
        path=ext_store)
    return req


def test_sync_profile_missing_never_ready(ext_store):
    req = _pending(ext_store)
    state = json.loads(ext_store.read_text(encoding="utf-8"))
    del state["profiles"]["sp"]
    ext_store.write_text(json.dumps(state), encoding="utf-8")
    syn = er.sync_approval_status(
        req["id"], space_id="sp",
        approval_lookup=lambda a: "approved", path=ext_store)
    assert syn["status"] != "ready_to_send"
    assert syn["approval_id"] is None


def test_sync_catalog_line_removed_never_ready(ext_store):
    req = _pending(ext_store)
    # 目录行被删：草稿价无法按当前目录复核毛利/MOQ，不得待发送。
    er.configure_profile(space_id="sp", name="t", catalog=[],
                         floor_margin="0.25", path=ext_store)
    syn = er.sync_approval_status(
        req["id"], space_id="sp",
        approval_lookup=lambda a: "approved", path=ext_store)
    assert syn["status"] != "ready_to_send"
    assert syn["below_floor"] is True


def test_request_approval_catalog_line_removed_blocked(ext_store):
    req = er.register_request(
        space_id="sp", raw_text="widget 100 pcs, a@b.com", path=ext_store)
    er.configure_profile(space_id="sp", name="t", catalog=[],
                         floor_margin="0.25", path=ext_store)
    with pytest.raises(er.ExternalRequestBlocked):
        er.request_send_approval(
            req["id"], space_id="sp", card_creator=lambda r: "apr1",
            path=ext_store)
