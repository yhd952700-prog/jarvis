"""技术簇网关+Adapter+UI 入口测试（2026-12-23）。

网关 /v1/tech-cluster/*：Space 服务端验成员（非成员中性 404）、
开关 define Owner 专属（非 owner 成员 403）、灰度绕正式包门拒绝且
bypasses_release_gate 恒 False、续传账本跨 Space 不可见且
committed_to_disk 恒 False、边缘 egress 恒 False、协作冲突不
自动合并。UI：Adapter 方法与设置内页技术行在位，不新增一级入口。
"""
from __future__ import annotations

import base64
import hashlib
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import tech_cluster_api
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)

ROOT = Path(__file__).resolve().parents[1]


def _ctx(principal="root"):
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal, parent_id=None, depth=0, root_id=principal)
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,))


@pytest.fixture()
def client(monkeypatch):
    def fake_space_gate(ctx, space_id, required_roles=None):
        # s1: owner; s2: member（写可、非 owner）; 其余中性 404
        roles = {"s1": "owner", "s2": "member"}
        if space_id not in roles:
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        if required_roles and roles[space_id] not in required_roles:
            raise HTTPException(403, detail={
                "code": "space_role_required",
                "message": "该操作需要更高的 Space 角色。"})
        return None

    monkeypatch.setattr(tech_cluster_api, "require_space_context",
                        fake_space_gate)
    # Endpoints call the consolidated _read_gate/_write_gate
    # aliases (space_guard single authority); patching only
    # require_space_context left the real gate in place and
    # every s1/s2 request 404'd (CI 52920303145, 6 FAILED).
    def fake_read_gate(ctx, space_id):
        fake_space_gate(ctx, space_id)
        return space_id

    def fake_write_gate(ctx, space_id):
        fake_space_gate(ctx, space_id)
        return space_id

    monkeypatch.setattr(tech_cluster_api, "_read_gate", fake_read_gate)
    monkeypatch.setattr(tech_cluster_api, "_write_gate", fake_write_gate)
    from src.common.feature_flags import FlagRegistry
    from src.common.resumable_upload import UploadLedger
    monkeypatch.setattr(tech_cluster_api, "_flags", FlagRegistry())
    monkeypatch.setattr(tech_cluster_api, "_uploads", UploadLedger())
    app = FastAPI()
    app.include_router(tech_cluster_api.router)
    app.dependency_overrides[require_account_principal] = lambda: _ctx()
    app.dependency_overrides[require_write_account_principal] = (
        lambda: _ctx())
    return TestClient(app, raise_server_exceptions=False)


def test_overview_retained_and_not_exposed(client):
    r = client.get("/v1/tech-cluster/overview", params={"space_id": "s1"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["wired"]) == 7
    keys = {x["key"] for x in body["retained"]}
    assert {"tus_transport", "tech_ops", "fulltext_search",
            "vector_search", "i18n"} <= keys
    assert body["bypasses_release_gate"] is False
    assert body["committed_to_disk"] is False
    assert body["egress"] is False
    assert "flag_persistence_restart_clears" in body["not_exposed"]
    r = client.get("/v1/tech-cluster/overview",
                   params={"space_id": "nope"})
    assert r.status_code == 404


def test_flag_define_owner_only_and_evaluate(client):
    # 非 owner 成员（s2 member）变更开关 403
    r = client.post("/v1/tech-cluster/feature-flags/define", json={
        "space_id": "s2", "key": "new_ui", "percentage": 100})
    assert r.status_code == 403, r.text
    # 非成员中性 404
    r = client.post("/v1/tech-cluster/feature-flags/define", json={
        "space_id": "nope", "key": "new_ui", "percentage": 100})
    assert r.status_code == 404
    # owner 定义 + 评估；approval_required 透传不绕审批
    r = client.post("/v1/tech-cluster/feature-flags/define", json={
        "space_id": "s1", "key": "new_ui", "spaces": ["s1"],
        "approval_required": True})
    assert r.status_code == 200, r.text
    assert r.json()["persisted"] is False
    r = client.post("/v1/tech-cluster/feature-flags/evaluate", json={
        "space_id": "s1", "key": "new_ui"})
    assert r.json()["enabled"] is True
    assert r.json()["approval_required"] is True
    # 未定义默认关；他 Space 评估不可见定义作用域外
    r = client.post("/v1/tech-cluster/feature-flags/evaluate", json={
        "space_id": "s1", "key": "undefined_flag"})
    assert r.json()["enabled"] is False
    r = client.post("/v1/tech-cluster/feature-flags/evaluate", json={
        "space_id": "s2", "key": "new_ui"})
    assert r.json()["enabled"] is False


def test_money_time_naive_and_stale_fx_rejected(client):
    r = client.post("/v1/tech-cluster/money-time/convert", json={
        "space_id": "s1", "timestamp_utc": "2026-12-23T12:00:00Z",
        "zone": "Asia/Shanghai", "minor": 12345, "currency": "USD"})
    assert r.status_code == 200, r.text
    assert r.json()["local"].startswith("2026-12-23 20:00:00")
    assert r.json()["money"] == "USD 123.45"
    r = client.post("/v1/tech-cluster/money-time/convert", json={
        "space_id": "s1", "timestamp_utc": "2026-12-23T12:00:00",
        "zone": "Asia/Shanghai", "minor": 100, "currency": "USD"})
    assert r.status_code == 422  # 裸本地时间拒绝
    r = client.post("/v1/tech-cluster/money-time/convert", json={
        "space_id": "s1", "timestamp_utc": "2026-12-23T12:00:00Z",
        "zone": "UTC", "minor": 10000, "currency": "USD",
        "to_currency": "CNY", "now_utc": "2026-12-23T12:00:00Z",
        "fx_snapshot": {"from": "USD", "to": "CNY", "rate": "7.2",
                        "source": "test", "as_of_utc": "2026-12-20T00:00:00Z"},
        "max_age_seconds": 3600})
    assert r.status_code == 422  # 汇率过期拒绝


def test_upload_ledger_cross_space_and_no_commit(client):
    r = client.post("/v1/tech-cluster/uploads/ledger", json={
        "space_id": "s1", "total_bytes": 5, "filename": "a.txt"})
    assert r.status_code == 201, r.text
    sid = r.json()["upload_id"]
    assert r.json()["committed_to_disk"] is False
    assert r.json()["transport_authority"] == "/v1/files/tus"
    chunk = base64.b64encode(b"hello").decode()
    # 跨 Space append 按不存在拒绝
    r = client.post(f"/v1/tech-cluster/uploads/ledger/{sid}/append", json={
        "space_id": "s2", "offset": 0, "chunk_base64": chunk})
    assert r.status_code == 422
    # offset 不符拒绝
    r = client.post(f"/v1/tech-cluster/uploads/ledger/{sid}/append", json={
        "space_id": "s1", "offset": 3, "chunk_base64": chunk})
    assert r.status_code == 422
    r = client.post(f"/v1/tech-cluster/uploads/ledger/{sid}/append", json={
        "space_id": "s1", "offset": 0, "chunk_base64": chunk})
    assert r.json()["offset"] == 5
    r = client.post(f"/v1/tech-cluster/uploads/ledger/{sid}/complete",
                    json={"space_id": "s1"})
    assert r.json()["sha256"] == hashlib.sha256(b"hello").hexdigest()
    assert r.json()["committed_to_disk"] is False


def test_collab_conflict_not_auto_merged(client):
    r = client.post("/v1/tech-cluster/collab/check", json={
        "space_id": "s1", "vector_a": {"a": 2}, "vector_b": {"b": 1},
        "peers": [{"actor": "x", "space_id": "s1", "last_seen_utc": 100},
                  {"actor": "y", "space_id": "s2", "last_seen_utc": 100}],
        "now": 110, "ttl_seconds": 60})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["relation"] == "concurrent"
    assert body["conflict"] is True
    assert body["auto_merged"] is False
    assert [p["actor"] for p in body["presence"]["online"]] == ["x"]
    assert body["presence"]["other_space"] == 1


def test_edge_capacity_canary_gates(client):
    r = client.post("/v1/tech-cluster/edge/readiness", json={
        "space_id": "s1", "target": "cloud_edge",
        "model": {"license": "MIT", "size_mb": 100},
        "device": {"ram_mb": 4096, "disk_free_mb": 10000}})
    assert r.json()["ready"] is False
    assert r.json()["egress"] is False
    assert r.json()["hughes_approval_required"] is True
    r = client.post("/v1/tech-cluster/edge/readiness", json={
        "space_id": "s1",
        "model": {"license": "CC-BY-NC-4.0", "size_mb": 100},
        "device": {"ram_mb": 4096, "disk_free_mb": 10000}})
    assert r.json()["ready"] is False  # NC 权重拒绝
    r = client.post("/v1/tech-cluster/capacity/assess", json={
        "space_id": "s1", "usage": {"disk_quota_pct": 101},
        "budgets": {"disk_quota_pct": 100}})
    assert r.json()["decision"] == "block"
    # 灰度绕正式包门拒绝（负测）
    r = client.post("/v1/tech-cluster/canary/decide", json={
        "space_id": "s1", "bypass_release_gate": True,
        "metrics": {"rollout_pct": 10, "error_rate": 0,
                    "max_error_rate": 0.01, "samples": 1000,
                    "min_samples": 100}})
    assert r.status_code == 422
    r = client.post("/v1/tech-cluster/canary/decide", json={
        "space_id": "s1",
        "metrics": {"rollout_pct": 10, "error_rate": 0,
                    "max_error_rate": 0.01, "samples": 1000,
                    "min_samples": 100}})
    assert r.json()["decision"] == "promote"
    assert r.json()["bypasses_release_gate"] is False
    assert r.json()["requires_formal_release_gate"] is True


def test_non_member_all_endpoints_404(client):
    for path, payload in [
        ("/v1/tech-cluster/feature-flags/evaluate", {"key": "x"}),
        ("/v1/tech-cluster/money-time/convert", {
            "timestamp_utc": "2026-12-23T12:00:00Z", "zone": "UTC",
            "minor": 1, "currency": "USD"}),
        ("/v1/tech-cluster/collab/check", {}),
        ("/v1/tech-cluster/edge/readiness", {}),
        ("/v1/tech-cluster/capacity/assess", {"budgets": {"a": 1}}),
        ("/v1/tech-cluster/canary/decide", {"metrics": {}}),
        ("/v1/tech-cluster/uploads/ledger",
         {"total_bytes": 1, "filename": "a.txt"}),
    ]:
        r = client.post(path, json={"space_id": "nope", **payload})
        assert r.status_code == 404, (path, r.text)


def test_adapter_and_settings_ui_wired():
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    for name in ("techOverview", "techFlagDefine", "techFlagEvaluate",
                 "techMoneyTime", "techUploadLedgerCreate",
                 "techUploadLedgerAppend", "techUploadLedgerComplete",
                 "techCollabCheck", "techEdgeReadiness",
                 "techCapacityAssess", "techCanaryDecide"):
        assert f"function {name}(" in html, name
        assert f"{name}: {name}" in html, name
    assert "/v1/tech-cluster/overview" in html
    for kind in ("tech-overview", "tech-flag", "tech-money-time",
                 "tech-assess"):
        assert f'kind==="{kind}"' in html, kind
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    for label in ("技术簇总览", "功能开关", "时区货币", "技术判定"):
        assert label in island, label
    for kind in ("tech-overview", "tech-flag", "tech-money-time",
                 "tech-assess"):
        assert f'"{kind}"' in island, kind
    main = (ROOT / "src" / "gateway" / "main.py").read_text(
        encoding="utf-8")
    assert "tech_cluster_router" in main
