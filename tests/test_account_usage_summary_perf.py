"""R2 回归：usage 汇总不得逐行重放 ``BillingEngine.record_usage``。

定性（USAGE-TIMEOUT-VERDICT）：旧 ``_billing_report`` 对每一行调用带
``@observe`` 的 ``record_usage``，逐行触发日志脱敏正则格式化链，端点
延迟随账本行数线性增长（约 1.3–1.8ms/行，1,513 行单次约 3s）。

本文件锁三件事：
1. 新 ``_billing_report``（单遍无副作用 ``estimate_cost`` 算价）与旧
   「逐行 record_usage 重放」的报表逐字段相等（含缓存行、未知模型、
   缓存量大于输入量的钳制边界）；
2. ``usage_summary`` 的 SQL 聚合口径与旧全量分桶口径一致（总量 /
   by_key_owner / by_route / by_reasoning / 成员视角）；
3. 大账本下 ``usage_summary`` 延迟有界（性能回归位），且 key_owner
   索引已建。
"""
from __future__ import annotations

import sqlite3
import time

import pytest

from src.gateway import account_usage

PRICES = {"alpha": 0.002, "beta": 0.005}


@pytest.fixture()
def usage_db(tmp_path, monkeypatch):
    monkeypatch.setenv("LIUHAO_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))
    monkeypatch.setattr(
        account_usage, "_price_table", lambda models: dict(PRICES)
    )
    account_usage._initialised.clear()
    yield tmp_path
    account_usage._initialised.clear()


def _reference_report(usages):
    """旧口径金标准：真 BillingEngine 逐行 record_usage 重放。"""
    from src.ai.economy import BillingEngine

    engine = BillingEngine(dict(PRICES))
    for usage in usages:
        model, tokens_in, tokens_out = usage[0], usage[1], usage[2]
        cache_read = usage[3] if len(usage) > 3 else 0
        cache_write = usage[4] if len(usage) > 4 else 0
        engine.record_usage(
            model, tokens_in, tokens_out,
            cache_read=cache_read, cache_write=cache_write,
        )
    return engine.usage_report()


def test_billing_report_matches_record_usage_replay(usage_db):
    usages = [
        ("alpha", 1000, 500, 0, 0),
        ("alpha", 2000, 100, 800, 100),   # 带缓存行
        ("alpha", 100, 10, 500, 0),       # 缓存读大于输入：uncached 钳 0
        ("beta", 3000, 700, 0, 0),
        ("gamma", 900, 90, 0, 0),          # 未定价模型
        ("alpha", 0, 0, 0, 0),
        ("beta", 10, 5),                   # 旧三元组
    ]
    models = [u[0] for u in usages]
    assert account_usage._billing_report(models, usages) == _reference_report(usages)
    assert account_usage._billing_report([], []) == _reference_report([])


def test_usage_summary_aggregation_and_scopes(usage_db):
    rows = [
        # actor, key_owner, model, in, out, grade, reasoning
        ("root", "root", "alpha", 1000, 500, "hard", ""),
        ("root", "root", "beta", 2000, 200, "light", "openai:reasoning_effort=high"),
        ("alice", "root", "alpha", 500, 50, "hard", ""),
        ("alice", "alice", "gamma", 100, 10, "", ""),
    ]
    for i, (actor, owner, model, ti, to, grade, reasoning) in enumerate(rows):
        assert account_usage.record_usage(
            actor=actor, key_owner=owner, model=model,
            tokens_in=ti, tokens_out=to, route_grade=grade,
            reasoning=reasoning, correlation_id=f"c-{i}", estimated=False,
        )

    root_view = account_usage.usage_summary(
        "root", include_callers=True, owners=("root", "alice")
    )
    assert root_view["calls"] == 4
    assert root_view["tokens_in"] == 3600
    assert root_view["tokens_out"] == 760
    assert root_view["total_tokens"] == 4360
    by_owner = {b["key_owner"]: b for b in root_view["by_key_owner"]}
    assert by_owner["root"]["calls"] == 3
    assert by_owner["alice"]["calls"] == 1
    by_route = {b["route_grade"]: b for b in root_view["by_route"]}
    assert by_route["hard"]["calls"] == 2
    assert by_route["hard"]["cost"] is not None
    # gamma 未定价：桶级 cost_complete=False、明细 cost=None，如实透传未计入
    assert by_route[""]["cost_complete"] is False
    assert by_route[""]["unknown_models"] == ["gamma"]
    assert by_route[""]["by_model"][0]["cost"] is None
    assert root_view["cost_complete"] is False
    assert root_view["unknown_models"] == ["gamma"]
    by_actor = {b["actor"]: b for b in root_view["by_actor"]}
    assert by_actor["alice"]["calls"] == 2

    member_view = account_usage.usage_summary(
        "alice", include_callers=False, owners=("alice",)
    )
    assert "by_actor" not in member_view
    assert member_view["calls"] == 1  # 只统计本人发起（actor=alice 且 owner 域内）
    assert member_view["tokens_in"] == 100


def test_usage_summary_large_ledger_latency_bounded(usage_db):
    account_usage.record_usage(
        actor="root", key_owner="root", model="alpha",
        tokens_in=1, tokens_out=1, correlation_id="seed", estimated=False,
    )
    path = account_usage.db_path()
    conn = sqlite3.connect(path)
    conn.executemany(
        "INSERT INTO account_usage_events (created_at, actor, key_owner, model,"
        " tokens_in, tokens_out, correlation_id, route_grade, reasoning)"
        " VALUES ('2026-11-01T00:00:00+00:00', 'root', 'root', 'alpha',"
        " 100, 50, ?, 'hard', '')",
        [(f"bulk-{i}",) for i in range(3000)],
    )
    conn.commit()
    index_names = {
        row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index'"
        )
    }
    conn.close()
    assert "idx_usage_key_owner" in index_names

    start = time.time()
    summary = account_usage.usage_summary(
        "root", include_callers=True, owners=("root",)
    )
    elapsed = time.time() - start
    assert summary["calls"] == 3001
    # 旧实现约 1.3–1.8ms/行 → 3,001 行约 4–5.4s；新实现应为亚秒级。
    # 阈值留足机器负载余量，但旧行为必然越线。
    assert elapsed < 1.5, f"usage_summary took {elapsed:.2f}s for 3001 rows"
