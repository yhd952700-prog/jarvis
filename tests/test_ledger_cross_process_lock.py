"""账本跨进程锁残留（2026-12-25 能力残留 B 片）。

外部请求 / RSS 是整份 JSON 账本 read-modify-write：原子写只保证
不写坏文件，进程内 threading.Lock 只串行化同进程线程。两个网关/
巡检进程并发时后写者整份覆盖先写者 = 静默丢更新。本文件用真
子进程并发证明修复前后行为；成本账本是 SQLite，另测同
correlation_id 跨进程幂等（check-then-insert 须在写事务内）。
"""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run_workers(script: str, args_list: list[list[str]],
                 env_extra: dict[str, str] | None = None) -> None:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT)
    env.update(env_extra or {})
    procs = [
        subprocess.Popen(
            [sys.executable, "-c", script, *args],
            cwd=str(ROOT), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for args in args_list
    ]
    for proc in procs:
        out, err = proc.communicate(timeout=180)
        assert proc.returncode == 0, f"worker failed: {out}\n{err}"


def test_external_requests_no_lost_update_across_processes(tmp_path):
    store = tmp_path / "external-requests.json"
    script = """
import sys
from pathlib import Path
from src.ai.external_requests import configure_profile
store, tag, count = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
catalog = [{"sku": f"SKU-{i}", "name": "x" * 40,
            "keywords": ["k" * 30], "unit_cost": "1",
            "list_price": "2"} for i in range(40)]
for i in range(count):
    configure_profile(space_id=f"{tag}-{i}", name=tag,
                      catalog=catalog, path=store)
"""
    _run_workers(script, [[str(store), "a", "40"],
                          [str(store), "b", "40"]])
    state = json.loads(store.read_text(encoding="utf-8"))
    assert len(state["profiles"]) == 80


def test_rss_no_lost_update_across_processes(tmp_path):
    store = tmp_path / "rss-monitor.json"
    store.write_text(json.dumps({
        "subscriptions": [{
            "id": "sub1", "space_id": "s1", "name": "feed",
            "url": "https://example.com/feed.xml",
            "interval_seconds": 3600, "enabled": True,
            "created_at": 0, "last_fetch_at": None,
            "last_status": None, "last_error": None,
            "consecutive_failures": 0, "etag": None,
            "last_modified": None}],
        "entries": [], "seen_keys": []}), encoding="utf-8")
    script = """
import sys
from pathlib import Path
from src.ai import rss_monitor as rss
rss._audit = lambda *a, **k: None
store, count = Path(sys.argv[1]), int(sys.argv[2])
def boom(url, **kw):
    raise RuntimeError("down")
for _ in range(count):
    out = rss.fetch_subscription("sub1", space_id="s1", path=store,
                                 fetcher=boom)
    assert out["status"] == "network_error", out
"""
    _run_workers(script, [[str(store), "40"], [str(store), "40"]])
    state = json.loads(store.read_text(encoding="utf-8"))
    assert state["subscriptions"][0]["consecutive_failures"] == 80


def test_cost_usage_correlation_idempotent_across_processes(tmp_path):
    db = tmp_path / "account_usage.sqlite3"
    env = {"JARVIS_ACCOUNT_USAGE_DB": str(db)}
    # 先建库建表，避免子进程首开迁移与父进程持锁互相干扰。
    _run_workers(
        "from src.gateway.account_usage import _connect\n"
        "_connect().close()\n", [[]], env)
    script = """
from src.gateway import account_usage
# 库已由父进程建好；跳过首开迁移的 UPDATE，否则它先在父锁上排队，
# 查重 SELECT 根本没机会在释放前执行，测不到 check-then-insert 竞态。
account_usage._initialised[account_usage.db_path()] = True
ok = account_usage.record_usage(actor="bot1", key_owner="bot1", model="m",
                  tokens_in=1, tokens_out=1,
                  correlation_id="corr-xproc-1", space_id="s1")
assert ok
"""
    # 父进程持写事务：两子进程的查重 SELECT 都先看到空（旧实现），
    # 释放后双双插入重复计费行；修复后 BEGIN IMMEDIATE 串行化，
    # 后到者在事务内查重命中，只留一行。
    holder = sqlite3.connect(str(db), timeout=10)
    holder.execute("BEGIN IMMEDIATE")
    holder.execute(
        "UPDATE account_usage_events SET model=model WHERE 0")
    env_full = dict(os.environ, PYTHONPATH=str(ROOT), **env)
    procs = [subprocess.Popen(
        [sys.executable, "-c", script], cwd=str(ROOT), env=env_full,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for _ in range(2)]
    time.sleep(8.0)
    holder.rollback()
    holder.close()
    for proc in procs:
        out, err = proc.communicate(timeout=60)
        assert proc.returncode == 0, f"worker failed: {out}\n{err}"
    with sqlite3.connect(str(db)) as conn:
        rows = conn.execute(
            "SELECT COUNT(*) FROM account_usage_events "
            "WHERE correlation_id='corr-xproc-1'").fetchone()[0]
    assert rows == 1


def test_finance_ledger_no_lost_update_across_processes(tmp_path):
    store = tmp_path / "finance-ledger.json"
    script = """
import sys
from pathlib import Path
from src.ai.finance_ledger import add_account
store, tag, count = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
for i in range(count):
    add_account(space_id="s1", name=f"{tag}-{i}",
                account_type="asset", path=store)
"""
    _run_workers(script, [[str(store), "a", "40"],
                          [str(store), "b", "40"]])
    state = json.loads(store.read_text(encoding="utf-8"))
    assert len(state["accounts"]) == 80


# 同模板 JSON 账本：损坏一律 fail-closed 抛本模块错误且原文件
# 原样保留，绝不吞成空账本被下一次写入整份覆盖。
_CORRUPT_CASES = [
    ("src.ai.finance_ledger", "FinanceError"),
    ("src.ai.opinion_monitor", "OpinionError"),
    ("src.ai.social_queue", "SocialQueueError"),
    ("src.ai.contract_expiry", "ContractExpiryError"),
    ("src.ai.health_summary", "HealthError"),
    ("src.ai.seo_check", "SeoError"),
    ("src.ai.supplier_compare", "SupplierCompareError"),
    ("src.ai.support_draft", "SupportDraftError"),
    ("src.ai.evidence_chain", "EvidenceChainError"),
    ("src.ai.opportunity_radar", "RadarError"),
]


def test_corrupt_ledgers_fail_closed_and_preserve_file(tmp_path):
    import importlib

    import pytest

    for mod_name, err_name in _CORRUPT_CASES:
        mod = importlib.import_module(mod_name)
        store = tmp_path / (mod_name.rsplit(".", 1)[-1] + ".json")
        store.write_text("{not json", encoding="utf-8")
        with pytest.raises(getattr(mod, err_name)):
            mod._load(store)
        assert store.read_text(encoding="utf-8") == "{not json"
        # 形状非法同样 fail-closed；不存在仍是空账本（不误伤首用）
        store.write_text('{"unexpected": 1}', encoding="utf-8")
        # 未知键但缺账本键时 setdefault 补齐属兼容旧账本，不断言抛错；
        # 根节点非对象必须抛。
        store.write_text('["not", "a", "dict"]', encoding="utf-8")
        with pytest.raises(getattr(mod, err_name)):
            mod._load(store)
        assert isinstance(mod._load(tmp_path / "absent.json"), dict)
