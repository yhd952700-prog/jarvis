"""技术20候选真集成测试（2026-12-23）。

覆盖真缺口7薄切片：功能开关（OpenFeature 语义、Space 作用域、
fail-closed）、时区货币（UTC+IANA、整数最小单位、汇率快照）、
断点续传（tus 语义 offset 账本）、实时协作（版本向量/冲突/在场）、
边缘计算就绪（权重许可门、云边缘须批准）、容量预算硬闸、
灰度分桶晋升门。零新依赖、纯本地确定性逻辑。
"""
from __future__ import annotations

import pytest

from src.common.canary_gate import decide_canary
from src.common.capacity_budget import assess_capacity
from src.common.collab_edit import (
    compare_version_vectors,
    presence_status,
)
from src.common.edge_readiness import assess_edge_readiness
from src.common.feature_flags import FlagRegistry
from src.common.money_time import (
    Money,
    convert_money,
    format_in_zone,
    parse_utc,
)
from src.common.resumable_upload import UploadLedger


# --- 功能开关 ---
def test_flag_undefined_fail_closed():
    reg = FlagRegistry()
    out = reg.evaluate("nope", space_id="s1", subject="u1")
    assert out["enabled"] is False
    assert out["reason"] == "undefined_flag"


def test_flag_space_scope_and_allowlist():
    reg = FlagRegistry()
    reg.define("new_ui", spaces={"s1"}, allowlist={"u9"})
    assert reg.evaluate("new_ui", space_id="s1", subject="u1")["enabled"]
    assert not reg.evaluate("new_ui", space_id="s2", subject="u1")["enabled"]
    assert reg.evaluate("new_ui", space_id="s2", subject="u9")["enabled"]


def test_flag_percentage_deterministic_and_bad_input():
    reg = FlagRegistry()
    reg.define("rollout", percentage=50)
    a = reg.evaluate("rollout", space_id="s1", subject="u1")
    b = reg.evaluate("rollout", space_id="s1", subject="u1")
    assert a == b
    assert reg.evaluate("rollout", space_id="", subject="u1")["enabled"] is False
    with pytest.raises(ValueError):
        reg.define("bad", percentage=101)


def test_flag_never_bypasses_approval():
    reg = FlagRegistry()
    reg.define("spend", percentage=100, approval_required=True)
    out = reg.evaluate("spend", space_id="s1", subject="u1")
    assert out["enabled"] is True
    assert out["approval_required"] is True


# --- 时区货币 ---
def test_money_integer_minor_units_only():
    m = Money(minor=12345, currency="USD")
    assert m.format() == "USD 123.45"
    assert Money(minor=500, currency="JPY").format() == "JPY 500"
    with pytest.raises(ValueError):
        Money(minor=1.5, currency="USD")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        Money(minor=100, currency="XXX")


def test_time_utc_storage_and_zone_display():
    dt = parse_utc("2026-12-23T10:00:00Z")
    assert format_in_zone(dt, "Asia/Shanghai").startswith("2026-12-23 18:00")
    with pytest.raises(ValueError):
        parse_utc("2026-12-23 10:00:00")  # 裸本地时间拒绝
    with pytest.raises(ValueError):
        format_in_zone(dt, "Not/AZone")


def test_fx_snapshot_requires_source_and_freshness():
    m = Money(minor=10000, currency="USD")
    snap = {"from": "USD", "to": "CNY", "rate": "7.20",
            "source": "manual", "as_of_utc": "2026-12-23T09:00:00Z"}
    out = convert_money(m, "CNY", snap, now_utc="2026-12-23T10:00:00Z",
                        max_age_seconds=86400)
    assert out == Money(minor=72000, currency="CNY")
    with pytest.raises(ValueError):
        convert_money(m, "CNY", {**snap, "source": ""},
                      now_utc="2026-12-23T10:00:00Z", max_age_seconds=86400)
    with pytest.raises(ValueError):
        convert_money(m, "CNY", snap, now_utc="2026-12-25T10:00:00Z",
                      max_age_seconds=86400)


# --- 断点续传 ---
def test_upload_offset_ledger_and_space_binding():
    led = UploadLedger()
    sid = led.create(space_id="s1", total_bytes=10, filename="a.bin")
    assert led.append(sid, space_id="s1", offset=0, chunk=b"12345") == 5
    with pytest.raises(ValueError):
        led.append(sid, space_id="s1", offset=0, chunk=b"x")  # offset 不符
    with pytest.raises(ValueError):
        led.append(sid, space_id="s2", offset=5, chunk=b"x")  # 跨 Space
    assert led.append(sid, space_id="s1", offset=5, chunk=b"67890") == 10
    done = led.complete(sid, space_id="s1")
    assert done["complete"] is True and len(done["sha256"]) == 64


def test_upload_overflow_and_incomplete_rejected():
    led = UploadLedger()
    sid = led.create(space_id="s1", total_bytes=3, filename="a.bin")
    with pytest.raises(ValueError):
        led.append(sid, space_id="s1", offset=0, chunk=b"1234")
    with pytest.raises(ValueError):
        led.complete(sid, space_id="s1")


# --- 实时协作 ---
def test_version_vector_compare():
    assert compare_version_vectors({"a": 2}, {"a": 1}) == "ahead"
    assert compare_version_vectors({"a": 1}, {"a": 2}) == "behind"
    assert compare_version_vectors({"a": 1}, {"a": 1}) == "equal"
    assert compare_version_vectors({"a": 2, "b": 0},
                                   {"a": 1, "b": 1}) == "concurrent"
    with pytest.raises(ValueError):
        compare_version_vectors({"a": -1}, {"a": 0})


def test_presence_expiry():
    peers = [{"actor": "u1", "space_id": "s1", "last_seen_utc": 1000},
             {"actor": "u2", "space_id": "s2", "last_seen_utc": 1000},
             {"actor": "u3", "space_id": "s1", "last_seen_utc": 100}]
    out = presence_status(peers, space_id="s1", now=1010, ttl_seconds=60)
    assert [p["actor"] for p in out["online"]] == ["u1"]
    assert out["expired"] == 1 and out["other_space"] == 1


# --- 边缘计算 ---
def test_edge_readiness_license_gate_and_cloud_approval():
    ok = assess_edge_readiness(
        model={"name": "m", "license": "MIT", "size_mb": 500},
        device={"ram_mb": 8192, "disk_free_mb": 10000})
    assert ok["ready"] is True and ok["egress"] is False
    nc = assess_edge_readiness(
        model={"name": "m", "license": "CC-BY-NC-4.0", "size_mb": 500},
        device={"ram_mb": 8192, "disk_free_mb": 10000})
    assert nc["ready"] is False
    cloud = assess_edge_readiness(
        model={"name": "m", "license": "MIT", "size_mb": 500},
        device={"ram_mb": 8192, "disk_free_mb": 10000}, target="cloud_edge")
    assert cloud["ready"] is False
    assert cloud["hughes_approval_required"] is True


# --- 容量预算 ---
def test_capacity_budget_hard_gate():
    out = assess_capacity(
        usage={"disk_quota_pct": 95.0, "queue_depth": 10, "ram_pct": 50.0},
        budgets={"disk_quota_pct": 90.0, "queue_depth": 100, "ram_pct": 85.0})
    assert out["decision"] == "block"
    assert out["breaches"] == ["disk_quota_pct"]
    ok = assess_capacity(usage={"ram_pct": 10.0}, budgets={"ram_pct": 85.0})
    assert ok["decision"] == "allow"
    with pytest.raises(ValueError):
        assess_capacity(usage={"ram_pct": -1.0}, budgets={"ram_pct": 85.0})


# --- 灰度发布 ---
def test_canary_gate_promote_hold_rollback():
    base = {"channel_from": "testing", "channel_to": "stable",
            "rollout_pct": 10, "error_rate": 0.001, "max_error_rate": 0.01,
            "samples": 500, "min_samples": 100}
    assert decide_canary(base)["decision"] == "promote"
    assert decide_canary({**base, "samples": 10})["decision"] == "hold"
    assert decide_canary({**base, "error_rate": 0.5})["decision"] == "rollback"
    out = decide_canary(base)
    assert out["bypasses_release_gate"] is False
    with pytest.raises(ValueError):
        decide_canary({**base, "rollout_pct": 101})
