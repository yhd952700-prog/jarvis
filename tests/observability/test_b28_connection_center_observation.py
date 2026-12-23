"""B28 旧 16 条 connection-center 路由观察守卫（2026-12-23）。

旧路由不假删：前端迁 connect-apps 账号面后，api_usage 观察归零才删。
本守卫钉住：16 路由清单与网关源码逐条一致、全被 api_usage 登记面
覆盖、计数持久跨重启、账本损坏 fail-closed（快照不抛错、不把不可读
读成零调用、零调用清单清空、gate 无效）。
"""
from __future__ import annotations

import re
from pathlib import Path

from src.observability.api_usage import (
    CONNECTION_CENTER_OPS,
    ApiUsageStore,
    classify_template,
)

_ROOT = Path(__file__).resolve().parents[2]
_SURFACE = "/v1/connection-center"


class _Route:
    def __init__(self, path):
        self.path = path


def _scope(template):
    return {"route": _Route(template)}


def _source_ops():
    """从网关源码装饰器实查旧路由（不 import 重网关模块）。"""
    ops = set()
    for rel in ("src/gateway/connection_center.py",
                "src/gateway/e11_capabilities.py"):
        text = (_ROOT / rel).read_text(encoding="utf-8")
        for m in re.finditer(
                r"@(?:router|callback_router|connection_router)"
                r"\.(get|post|put|delete|patch)\(\"([^\"]*)\"\)", text):
            ops.add((m.group(1).upper(), _SURFACE + m.group(2)))
    return ops


def test_sixteen_ops_match_gateway_source_and_classified():
    assert len(CONNECTION_CENTER_OPS) == 16
    assert set(CONNECTION_CENTER_OPS) == _source_ops()
    for _method, template in CONNECTION_CENTER_OPS:
        info = classify_template(template)
        assert info == {"group": "legacy", "surface": _SURFACE,
                        "id": "B-14"}, template


def test_zero_call_gate_valid_only_with_complete_registration(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start() is True
    snap = store.snapshot(legacy_ops=list(CONNECTION_CENTER_OPS))
    surface = snap["legacy_surfaces"][_SURFACE]
    assert surface["registered_ops"] == 16
    assert surface["total_calls"] == 0
    gate = surface["observation_gate"]
    assert gate["zero_call_evidence_valid"] is True
    assert gate["reasons"] == []
    assert snap["observation_ledger_error"] is None
    assert snap["observation_persisted"] is True
    # 登记不全（路由表缺条）不得冒充归零证据。
    partial = store.snapshot(legacy_ops=list(CONNECTION_CENTER_OPS)[:-1])
    gate = partial["legacy_surfaces"][_SURFACE]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "registered_ops_incomplete" in gate["reasons"]


def test_observed_call_invalidates_gate_and_persists(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.record("GET", _scope(_SURFACE), 200,
                        {"user-agent": "Mozilla/5.0"})
    assert store.record(
        "POST", _scope(_SURFACE + "/{service_id}/revoke"), 200, {})
    # 重启（新实例）计数续计、不归零。
    snap = ApiUsageStore(db).snapshot(
        legacy_ops=list(CONNECTION_CENTER_OPS))
    surface = snap["legacy_surfaces"][_SURFACE]
    assert surface["total_calls"] == 2
    assert surface["called_ops"] == 2
    gate = surface["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "calls_observed" in gate["reasons"]
    zero = {(z["method"], z["template"])
            for z in snap["legacy_zero_call_ops"]}
    assert ("GET", _SURFACE) not in zero
    assert len(zero) == 14


def test_corrupt_ledger_fail_closed_not_zero(tmp_path):
    db = tmp_path / "usage.db"
    db.write_bytes(b"not-a-sqlite-database" * 64)
    store = ApiUsageStore(str(db))
    assert store.start() is False
    assert store.record("GET", _scope(_SURFACE), 200, {}) is False
    snap = store.snapshot(legacy_ops=list(CONNECTION_CENTER_OPS))
    assert snap["observation_ledger_error"]
    assert snap["observation_persisted"] is False
    # 不可读绝不读成零：零调用清单清空，gate 无效带原因。
    assert snap["legacy_zero_call_ops"] == []
    assert snap["candidate196"]["zero_call_ops"] == []
    gate = snap["legacy_surfaces"][_SURFACE]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "observation_ledger_unreadable" in gate["reasons"]


def test_dropped_writes_invalidate_gate(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start() is True
    store._dropped = 1  # 进程内曾有计数写失败，证据不完整。
    snap = store.snapshot(legacy_ops=list(CONNECTION_CENTER_OPS))
    gate = snap["legacy_surfaces"][_SURFACE]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "dropped_writes" in gate["reasons"]


def test_pre_epoch_calls_do_not_pollute_window_gate(tmp_path):
    """迁移前调用不永久污染观察窗；epoch 后调用照常使 gate 无效。"""
    import sqlite3

    from src.observability.api_usage import SURFACE_EPOCHS

    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.start() is True
    assert store.record("GET", _scope(_SURFACE), 200, {})
    epoch = SURFACE_EPOCHS[_SURFACE]
    # 把这条调用拨回 epoch 前（迁移前预期流量）。
    conn = sqlite3.connect(db)
    conn.execute(
        "UPDATE api_usage_counts SET first_seen=?, last_seen=?",
        (epoch - 3600, epoch - 3600))
    conn.commit()
    conn.close()
    snap = ApiUsageStore(db).snapshot(
        legacy_ops=list(CONNECTION_CENTER_OPS))
    surface = snap["legacy_surfaces"][_SURFACE]
    assert surface["total_calls"] == 1  # 历史如实保留不隐藏
    assert surface["pre_epoch_ops"] == 1
    assert surface["window_called_ops"] == 0
    assert surface["observation_epoch"] == epoch
    assert surface["observation_gate"]["zero_call_evidence_valid"] is True
    zero = {(z["method"], z["template"])
            for z in snap["legacy_zero_call_ops"]}
    assert ("GET", _SURFACE) in zero  # 窗内零调用
    # epoch 后再有调用（旧安装前端/外部客户端）gate 立即无效。
    store2 = ApiUsageStore(db)
    assert store2.record("GET", _scope(_SURFACE), 200, {})
    snap2 = store2.snapshot(legacy_ops=list(CONNECTION_CENTER_OPS))
    surface2 = snap2["legacy_surfaces"][_SURFACE]
    assert surface2["window_called_ops"] == 1
    gate2 = surface2["observation_gate"]
    assert gate2["zero_call_evidence_valid"] is False
    assert "calls_observed" in gate2["reasons"]
