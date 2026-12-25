#!/usr/bin/env python3
"""candidate 存量权威16 深live E2E（2026-12-24 A片，后端真调用）。

此前技术簇只核 overview 登记+权威路径在位；本脚本逐项真执行：
性能调优/灾备演练/离线同步/插件沙箱/链路追踪/混沌测试/数据迁移/
消息队列/全文搜索/向量搜索/断点恢复/热更新/国际化/代码审查/
自动测试/服务器监控。

方式以实盘为准并在证据里逐项标注 mode：
- gateway-live：隔离网关真起（临时数据目录/随机端口/双 Space 种子）
  经 HTTP 真调用（知识库企业面搜索、code-graph、upgrade status、
  health/ready/metrics、tech-cluster overview、401/404/422 负例）；
- library-live：权威模块在临时目录真执行（缓存级联、备份+恢复
  演练、CRDT 合并、沙箱真拒、OTel span 真导出、混沌四场景、
  迁移门、事件总线投递/死信、向量库落盘重开、检查点续跑、
  签名清单验签/通道判定、词典真解析、pytest 子集真跑）。
实在只能库级/需外部条件（tantivy/alembic/graphify 未装、异地
灾备须 Hughes 批准、第二语言 i18next 触发）在 detail/trigger
如实写，不冒充网关 live。不碰生产数据、不填真实 Key、不外发、
不改界面。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_stock16_e2e.py [--evidence out.json] [--keep]
    [--skip-gateway] [--skip-pytest]
退出码：0=全部通过；1=有失败。
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
RESULTS = []
ITEMS = {}


def check(item, name, ok, detail=""):
    RESULTS.append({"item": item, "name": name, "ok": bool(ok),
                    "detail": str(detail)[:700]})
    print(f"[{'PASS' if ok else 'FAIL'}] {item} {name} {detail}",
          flush=True)
    return bool(ok)


def verdict(item, state):
    ITEMS[item] = state


def dig(obj, *keys):
    cur = obj
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def raises(fn, exc_types=(Exception,)):
    try:
        fn()
    except exc_types as exc:
        return exc
    return None


# ---------------------------------------------------------------- 库级真调用
def lib_performance(root):
    from src.performance.cache import (
        CacheTierUnavailableError, LRUCache, MultiTierCache,
        cache_tiers_available)
    from src.performance.cache_models import CacheTier
    c = LRUCache(max_size=3)
    for k in "abc":
        c.put(k, k.upper())
    assert c.get("a") == "A"          # a 变最近使用
    c.put("d", "D")                   # 淘汰最久未用 b
    st = c.get_stats()
    ok1 = check("性能调优", "lru_eviction_order_stats",
                c.get("b") is None and c.order == ["c", "a", "d"]
                and st.cache_hits >= 1 and st.cache_misses >= 1,
                f"order={c.order} hits={st.cache_hits} "
                f"misses={st.cache_misses}")
    c.put("ttl", "x", ttl=-1)
    ok2 = check("性能调优", "ttl_expired_miss_cleanup",
                c.get("ttl") is None and not c.contains("ttl"),
                "ttl=-1 立即过期")
    mt = MultiTierCache(memory_max_size=2,
                        disk_dir=str(root / "cache-disk"))
    mt.put("k1", {"v": 42}, tier=CacheTier.DISK)
    got = mt.get("k1")                # disk 命中并提升到 memory
    promoted = mt.memory_cache.get("k1")
    exc = raises(lambda: mt.put("k2", 1, tier=CacheTier.REDIS),
                 CacheTierUnavailableError)
    tiers = cache_tiers_available(disk_dir=str(root / "cache-disk"))
    ok3 = check("性能调优", "multitier_disk_cascade_redis_unavailable_raises",
                got == {"v": 42} and promoted == {"v": 42}
                and exc is not None
                and tiers[CacheTier.DISK]["available"] is True
                and tiers[CacheTier.REDIS]["available"] is False,
                f"tiers={ {k: v['available'] for k, v in tiers.items()} } "
                f"redis_reason={tiers[CacheTier.REDIS]['reason']}")
    verdict("性能调优", "library-live 真调用（LRU/TTL/磁盘级联；redis 未配如实不可用）"
            if ok1 and ok2 and ok3 else "缺陷")


def lib_dr(root):
    from src.backup.auto_backup import (
        auto_backup_source_paths, auto_backup_status,
        run_daily_auto_backup, run_temp_restore_drill)
    from src.backup.backup_manager import BackupManager
    from src.backup.dr_readiness import assess_dr_readiness
    data = root / "dr-data"
    data.mkdir(parents=True)
    (data / "note.txt").write_text("灾备演练样本\n" * 50,
                                   encoding="utf-8")
    conn = sqlite3.connect(str(data / "jarvis_ai_os.db"))
    conn.execute("CREATE TABLE t (name TEXT)")
    conn.execute("INSERT INTO t VALUES ('alpha')")
    conn.commit()
    conn.close()
    empty = assess_dr_readiness({"latest": None}, restore_drill_ok=False)
    # 加密自动备份是权威路径；pyrage 是 pyproject 主依赖，本机 venv
    # 未同步时如实标注触发，改走 BackupManager 未加密备份+恢复演练
    # 真跑（不冒充 age 加密已验）。
    encrypted_ok = False
    enc_note = ""
    try:
        meta = run_daily_auto_backup(
            data, respect_resource_pressure=False)
        encrypted_ok = bool(meta.backup_id)
        enc_note = f"age encrypted backup={meta.backup_id}"
    except ModuleNotFoundError as exc:
        enc_note = (f"pyrage 未装（{exc}）：pyproject 主依赖未同步到"
                    "本机 venv，age 加密备份待依赖同步后验")
    if not encrypted_ok:
        manager = BackupManager(
            backup_dir=data / "backups" / "auto",
            source_paths=auto_backup_source_paths(data),
            encryption_enabled=False)
        meta = manager.create_backup(description="stock16 drill")
    status = auto_backup_status(data)
    drill = run_temp_restore_drill(data)
    ready = assess_dr_readiness(
        status, restore_drill_ok=bool(drill["ok"]))
    ok = check("灾备演练", "backup_restore_drill_reconciled",
               bool(meta.backup_id)
               and drill["ok"] is True
               and drill["restored_files"] == drill["disk_files"] > 0
               and drill["restored_bytes"] == drill["disk_bytes"]
               and (not encrypted_ok
                    or dig(status, "latest", "encrypted") is True),
               f"backup={meta.backup_id} format="
               f"{drill.get('encryption_format')} files="
               f"{drill.get('restored_files')} {enc_note} engine="
               f"{status.get('incremental_engine')}")
    ok2 = check("灾备演练", "readiness_assessment_offsite_needs_hughes",
                empty["local_ready"] is False
                and any(f["kind"] == "no_local_backup"
                        and f["severity"] == "high"
                        for f in empty["findings"])
                and dig(ready, "offsite", "uploaded") is False
                and dig(ready, "offsite", "action")
                == "hughes_approval_required"
                and (ready["local_ready"] is True) == encrypted_ok,
                f"local_ready={ready['local_ready']} "
                f"findings={[f['kind'] for f in ready['findings']]} "
                "异地=触发项（花费+数据出境须 Hughes 批准），未上云未冒充")
    verdict("灾备演练",
            "library-live 真备份+真恢复演练+就绪评估；"
            + ("age 加密已验" if encrypted_ok
               else "age 加密待 pyrage 依赖同步（未冒充）")
            + "；异地触发待 Hughes"
            if ok and ok2 else "缺陷")

def lib_sync(root):
    from src.sync.engine import (
        build_bundle, make_entity, merge_docs, reconcile_doc,
        verify_bundle)
    base, _p, _d = reconcile_doc(None, {"title": "t0", "n": 1},
                                 client_id=111)
    a_doc, _p, _d = reconcile_doc(base, {"title": "tA", "n": 1},
                                  client_id=111)
    b_doc, _p, _d = reconcile_doc(base, {"title": "t0", "n": 2},
                                  client_id=222)
    _m, merged_ab, _d, conc_ab = merge_docs(a_doc, b_doc, client_id=111)
    _m, merged_ba, _d, conc_ba = merge_docs(b_doc, a_doc, client_id=222)
    ok1 = check("离线同步", "crdt_concurrent_diff_fields_converge",
                merged_ab == {"title": "tA", "n": 2}
                and merged_ba == merged_ab and conc_ab and conc_ba,
                f"merged={merged_ab}")
    a2, _p, _d = reconcile_doc(base, {"title": "fromA", "n": 1},
                               client_id=111)
    b2, _p, _d = reconcile_doc(base, {"title": "fromB", "n": 1},
                               client_id=222)
    _m, win_ab, _d, _c = merge_docs(a2, b2, client_id=111)
    _m, win_ba, _d, _c = merge_docs(b2, a2, client_id=222)
    ok2 = check("离线同步", "crdt_same_field_deterministic_converge",
                win_ab == win_ba
                and win_ab["title"] in ("fromA", "fromB"),
                f"winner={win_ab['title']} 两向一致")
    ent = make_entity("bots", "b1", "2026-12-24T00:00:00Z",
                      {"name": "x"}, crdt=a_doc)
    bundle = build_bundle("node-a", "owner-a", [ent])
    verify_bundle(bundle, expected_owner="owner-a")
    tampered = json.loads(json.dumps(bundle))
    tampered["entities"][0]["payload"]["name"] = "evil"
    exc1 = raises(lambda: verify_bundle(tampered,
                                        expected_owner="owner-a"),
                  ValueError)
    exc2 = raises(lambda: verify_bundle(bundle,
                                        expected_owner="owner-b"),
                  ValueError)
    ok3 = check("离线同步", "bundle_tamper_cross_owner_rejected",
                exc1 is not None and exc2 is not None,
                f"tamper={exc1} cross_owner={exc2}")
    verdict("离线同步", "library-live CRDT 真合并+包校验真拒"
            if ok1 and ok2 and ok3 else "缺陷")


def lib_sandbox(root):
    from src.plugins.sandbox.backends.base import ExecutionStatus
    from src.plugins.sandbox.backends.restricted_python_backend import (
        RestrictedPythonBackend, probe_restricted_python)
    backend = RestrictedPythonBackend()
    if not backend.is_available():
        check("插件沙箱", "restricted_python_available", False,
              f"probe={probe_restricted_python()}")
        verdict("插件沙箱", "缺陷（受限后端不可用）")
        return

    def run(code):
        return backend.execute(
            f"stock16-{abs(hash(code)) % 10**6}",
            command=["python", "-c", code], timeout=20,
            space_id="space-stock16-e2e")
    r_ok = run("result = sum(i*i for i in range(100))")
    ok1 = check("插件沙箱", "arithmetic_runs_in_sandbox",
                r_ok.success is True and r_ok.output == "328350",
                f"status={r_ok.status} output={r_ok.output}")
    rejected = []
    for code in ('import os\nresult = os.system("echo pwned")',
                 'result = open("/etc/passwd").read()',
                 'result = eval("1+1")',
                 'result = ().__class__.__base__.__subclasses__()'):
        r = run(code)
        rejected.append(r.success is False
                        and r.status == ExecutionStatus.REJECTED)
    ok2 = check("插件沙箱", "import_open_eval_dunder_rejected",
                all(rejected), f"rejected={rejected}")
    verdict("插件沙箱", "library-live 子进程真执行+四类逃逸真拒"
            "(docker/gVisor 强隔离未配，不冒充)"
            if ok1 and ok2 else "缺陷")


def lib_tracing(root):
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter)
    from src.observability.tracing import (
        create_span, current_trace_id, end_span, setup_tracing,
        shutdown_tracing, tracing_status)
    exporter = InMemorySpanExporter()
    provider = setup_tracing(
        service_name="jarvis-stock16-e2e",
        span_processor=SimpleSpanProcessor(exporter))
    trace_id = None
    try:
        with create_span("stock16.parent",
                         attributes={"space_id": "space-a"}):
            trace_id = current_trace_id()
            with create_span("stock16.child"):
                pass
        span = create_span("stock16.error")
        end_span(span, error=ValueError("boom-e2e"))
    finally:
        spans = exporter.get_finished_spans()
        status = tracing_status()
        shutdown_tracing()
    by_name = {s.name: s for s in spans}
    parent = by_name.get("stock16.parent")
    child = by_name.get("stock16.child")
    err = by_name.get("stock16.error")
    ok = check("链路追踪", "otel_spans_exported_parent_child_error",
               provider is not None and trace_id
               and parent is not None and child is not None
               and child.parent is not None
               and child.parent.span_id == parent.context.span_id
               and format(parent.context.trace_id, "032x") == trace_id
               and err is not None
               and err.status.status_code.name == "ERROR"
               and status["available"] is True
               and status["endpoint_configured"] is False,
               f"spans={sorted(by_name)} trace={trace_id} "
               "无 OTLP 端点不出网如实")
    verdict("链路追踪", "library-live OTel span 真产真导出（内存 exporter）"
            if ok else "缺陷")


def lib_chaos(root):
    from src.reliability.chaos_drill import SCENARIO_IDS, run_chaos_drill
    report = run_chaos_drill()
    ids = [s["id"] for s in report["scenarios"]]
    ok = check("混沌测试", "four_isolated_scenarios_report",
               ids == list(SCENARIO_IDS)
               and report["isolated"] is True
               and report["real_data_touched"] is False
               and report["counts"]["passed"] == 4
               and report["counts"]["failed"] == 0,
               f"counts={report['counts']} tier={report['tier']} "
               f"statuses={[s['status'] for s in report['scenarios']]}")
    verdict("混沌测试", "library-live 四场景隔离替身真跑（杀进程/断网/磁盘满阈值模拟/DB锁）"
            if ok else "缺陷")


def lib_migration(root):
    from src.upgrade import migration_registry as mr
    from src.upgrade.startup_migration import (
        StartupMigrationBlocked, ensure_data_migrated,
        _static_head_and_chain)
    static = _static_head_and_chain()
    head = static[0] if static else None

    def make_db(dirname, revision):
        d = root / dirname
        d.mkdir(parents=True)
        conn = sqlite3.connect(str(d / "jarvis_ai_os.db"))
        conn.execute("CREATE TABLE alembic_version "
                     "(version_num VARCHAR(32) NOT NULL)")
        if revision:
            conn.execute("INSERT INTO alembic_version VALUES (?)",
                         (revision,))
        conn.execute("CREATE TABLE rbac_users (id TEXT)")
        conn.execute("INSERT INTO rbac_users VALUES ('u1')")
        conn.commit()
        conn.close()
        return d

    fresh = root / "mig-fresh"
    fresh.mkdir()
    out_fresh = ensure_data_migrated(fresh)
    at_head = make_db("mig-head", head)
    out_head = ensure_data_migrated(at_head)
    old = make_db("mig-old", "006")
    before = hashlib.sha256(
        (old / "jarvis_ai_os.db").read_bytes()).hexdigest()
    exc_old = raises(lambda: ensure_data_migrated(old),
                     StartupMigrationBlocked)
    after = hashlib.sha256(
        (old / "jarvis_ai_os.db").read_bytes()).hexdigest()
    unknown = make_db("mig-unknown", "999")
    exc_unknown = raises(lambda: ensure_data_migrated(unknown),
                         StartupMigrationBlocked)
    ok1 = check("数据迁移", "fresh_head_old_unknown_paths_fail_closed",
                out_fresh.action == "fresh_install"
                and out_head.action == "up_to_date"
                and out_head.to_revision == head
                and exc_old is not None and before == after
                and exc_unknown is not None,
                f"head={head} head_detail={out_head.detail!r} "
                f"old_blocked={str(exc_old)[:120]!r} 数据未动={before == after}")
    # 登记覆盖：链 head 必须被登记表覆盖（Hughes 令每迁移登记）
    entries = mr.registry_index()
    covered = any(head and (head in e.migration_id
                            or head in e.summary)
                  for e in entries.values())
    exc_unreg = raises(lambda: mr.authorize_migration("nope-xyz"),
                       mr.MigrationGateError)
    destructive = [e for e in entries.values() if e.destructive]
    exc_dest = raises(
        lambda: mr.authorize_migration(destructive[0].migration_id),
        mr.MigrationGateError) if destructive else None
    ok2 = check("数据迁移", "registry_covers_head_gate_fail_closed",
                covered and exc_unreg is not None
                and exc_dest is not None,
                f"head={head} covered={covered} "
                f"entries={sorted(entries)}")
    verdict("数据迁移", "library-live 临时库真跑迁移门（alembic 未装：head 放行/旧版 fail-closed 如实）"
            if ok1 and ok2 else "缺陷")


def lib_queue(root):
    from src.kernels.event import Event, EventBus
    bus = EventBus(max_history=100)
    bus.initialize()
    got_a, got_b, got_all = [], [], []
    bus.subscribe("stock16.ping", lambda e: got_a.append(e.data),
                  space_id="space-a")
    bus.subscribe("stock16.ping", lambda e: got_b.append(e.data),
                  space_id="space-b")
    bus.subscribe("*", lambda e: got_all.append(e.type))
    corr = bus.publish(Event(type="stock16.ping", source="e2e",
                             data={"n": 1}, space_id="space-a"))
    ok1 = check("消息队列", "publish_space_isolated_delivery",
                got_a == [{"n": 1}] and got_b == []
                and got_all == ["stock16.ping"]
                and len(bus.get_correlation_chain(corr)) == 1,
                f"a={got_a} b={got_b} corr={corr[:8]}")

    def boom(_e):
        raise RuntimeError("handler-boom")
    bus.subscribe("stock16.boom", boom)
    bus.publish(Event(type="stock16.boom", source="e2e"))
    dead = bus.get_dead_letters()
    bus.pause()
    exc = raises(lambda: bus.publish(
        Event(type="stock16.ping", source="e2e", space_id="space-a")))
    dead_after_pause = bus.get_dead_letters()
    bus.resume()
    bus.publish(Event(type="stock16.ping", source="e2e",
                      data={"n": 2}, space_id="space-a"))
    stats = bus.stats()
    ok2 = check("消息队列", "handler_error_dead_letter_pause_refuses_resume",
                len(dead) == 1 and exc is not None
                and len(dead_after_pause) == 2
                and got_a == [{"n": 1}, {"n": 2}],
                f"dead={len(dead_after_pause)} stats={stats}")
    bus.shutdown()
    verdict("消息队列", "library-live 事件总线真投递/Space隔离/死信/暂停拒收"
            if ok1 and ok2 else "缺陷")


def lib_fulltext_lib(root):
    from src.common.fulltext_search import (
        FullTextUnavailable, ScopedFullTextIndex, tantivy_status)
    from src.common.search_tokens import segment_text
    status = tantivy_status()
    idx = ScopedFullTextIndex(root / "ft-index", "space-a")
    if status["available"]:
        idx.rebuild([{"doc_id": "d1", "group_id": "g1",
                      "scope_id": "space-a", "title": "制度",
                      "body": "甲公司机密制度全文"}],
                    fingerprint="fp1")
        hits = idx.search("机密制度")
        ok = check("全文搜索", "tantivy_scoped_index_search",
                   bool(hits), f"hits={hits}")
        verdict("全文搜索", "library-live tantivy 真索引真查"
                if ok else "缺陷")
    else:
        exc = raises(lambda: idx.rebuild([], fingerprint="fp"),
                     FullTextUnavailable)
        seg = segment_text("甲公司机密制度")
        ok = check("全文搜索", "tantivy_unavailable_honest_fts5_fallback",
                   status["mode"] == "fts5_bm25" and exc is not None
                   and bool(seg),
                   f"reason={status['reason']} segment={seg} "
                   "网关面 FTS5 真查见 gateway 段")
        verdict("全文搜索", "tantivy 未装如实降级 FTS5（网关真查）；装 tantivy extra 后切 BM25 权威"
                if ok else "缺陷")


def lib_vector(root):
    from src.knowledge.vector_store import PersistentVectorStore
    db = str(root / "vectors.db")
    store = PersistentVectorStore(db)
    store.insert("doc-a#0", [1.0, 0.0, 0.0],
                 {"space_id": "space-a", "owner_account_id": "alice",
                  "text": "甲"})
    store.insert("doc-b#0", [0.0, 1.0, 0.0],
                 {"space_id": "space-b", "owner_account_id": "bob",
                  "text": "乙"})
    store.insert("doc-a#1", [0.9, 0.1, 0.0],
                 {"space_id": "space-a", "owner_account_id": "alice",
                  "text": "甲2"})
    hits_a = store.search([1.0, 0.0, 0.0], top_k=5, space_id="space-a")
    hits_b = store.search([1.0, 0.0, 0.0], top_k=5, space_id="space-b")
    ok1 = check("向量搜索", "cosine_ranking_space_isolated",
                [h[0] for h in hits_a] == ["doc-a#0", "doc-a#1"]
                and hits_a[0][1] > hits_a[1][1] > 0
                and [h[0] for h in hits_b] == ["doc-b#0"],
                f"a={[(h[0], round(h[1], 3)) for h in hits_a]} "
                f"b={[h[0] for h in hits_b]}")
    store.delete("doc-a#1")
    close = getattr(store, "close", None)
    if callable(close):
        close()
    reopened = PersistentVectorStore(db)
    hits2 = reopened.search([1.0, 0.0, 0.0], top_k=5,
                            space_id="space-a")
    ok2 = check("向量搜索", "persistent_reopen_delete_holds",
                [h[0] for h in hits2] == ["doc-a#0"],
                f"reopened={[h[0] for h in hits2]}")
    close2 = getattr(reopened, "close", None)
    if callable(close2):
        close2()
    verdict("向量搜索", "library-live 持久向量库真插入/余弦排序/Space隔离/重开"
            if ok1 and ok2 else "缺陷")


def lib_checkpoint(root):
    from src.tasks.checkpoint import (
        CheckpointCorruptError, CheckpointedBatch)
    out = root / "batch.jsonl"
    calls = []
    crashed = []

    def work(item):
        calls.append(item)
        if item == "i3" and not crashed:
            crashed.append(True)
            raise RuntimeError("simulated crash")
        return {"done": item}
    batch = CheckpointedBatch(str(out), interval=2, scope="stock16")
    exc = raises(lambda: batch.run(["i1", "i2", "i3", "i4"], work),
                 RuntimeError)
    calls.clear()
    batch2 = CheckpointedBatch(str(out), interval=2, scope="stock16")
    records = batch2.run(["i1", "i2", "i3", "i4"], work)
    ok1 = check("断点恢复", "crash_resume_skips_completed_exactly_once",
                exc is not None and calls == ["i3", "i4"]
                and [r["id"] for r in records]
                == ["i1", "i2", "i3", "i4"],
                f"resume_calls={calls}")
    ckpt = Path(str(out) + ".checkpoint.json")
    payload = json.loads(ckpt.read_text(encoding="utf-8"))
    payload["completed_count"] = 999
    ckpt.write_text(json.dumps(payload), encoding="utf-8")
    batch3 = CheckpointedBatch(str(out), interval=2, scope="stock16")
    exc2 = raises(lambda: batch3.run(["i1"], work),
                  CheckpointCorruptError)
    batch3.rebuild_checkpoint()
    records2 = batch3.run(["i1", "i2", "i3", "i4"], work)
    ok2 = check("断点恢复", "corrupt_checkpoint_refused_rebuild_recovers",
                exc2 is not None and len(records2) == 4,
                f"corrupt={str(exc2)[:100]!r}")
    verdict("断点恢复", "library-live 崩溃续跑不重做+损坏检查点真拒+重建恢复"
            if ok1 and ok2 else "缺陷")


def lib_hot_update(root):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey)
    from src.upgrade.autoupdate import normalize_policy, run_auto_update
    from src.upgrade.channels import eligible_releases, normalize_channel
    from src.upgrade.errors import SignatureError
    from src.upgrade.manifest_trust import verify_manifest_signature
    key = Ed25519PrivateKey.generate()
    pub = key.public_key().public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw)
    from src.upgrade.manifest_trust import canonical_manifest_payload
    manifest = {"sequence": 7, "version": "2.0.1",
                "releases": [{"version": "2.0.1"}]}
    sig = key.sign(canonical_manifest_payload(manifest))
    signed = dict(manifest,
                  manifest_signature=base64.b64encode(sig).decode(),
                  manifest_signature_algorithm="ed25519")
    pub_b64 = base64.b64encode(pub).decode()
    verified = verify_manifest_signature(signed, pub_b64, require=True)
    tampered = dict(signed, version="9.9.9")
    exc1 = raises(lambda: verify_manifest_signature(
        tampered, pub_b64, require=True), SignatureError)
    exc2 = raises(lambda: verify_manifest_signature(
        manifest, pub_b64, require=True), SignatureError)
    ok1 = check("热更新", "signed_manifest_verify_tamper_unsigned_rejected",
                verified is True and exc1 is not None
                and exc2 is not None,
                f"tamper={exc1} unsigned={exc2}")

    class Rel:
        def __init__(self, version):
            self.version = version
    rels = [Rel("2.0.0"), Rel("2.1.0-beta.1"), Rel("2.0.1")]
    stable = [r.version for r in eligible_releases(rels, "stable")]
    beta = [r.version for r in eligible_releases(rels, "testing")]
    exc3 = raises(lambda: normalize_channel("nightly-xyz"), ValueError)

    class FakeManager:
        class config:
            channel = "stable"
        checked = False

        def check(self, trigger=""):
            FakeManager.checked = True
            raise AssertionError("off 策略不应查版")
    off = run_auto_update(FakeManager(), policy="off")
    ok2 = check("热更新", "channel_eligibility_policy_off_skips_check",
                stable == ["2.0.0", "2.0.1"]
                and "2.1.0-beta.1" in beta and exc3 is not None
                and normalize_policy(None) == "notify"
                and off["action"] == "none"
                and FakeManager.checked is False,
                f"stable={stable} testing={beta} off={off['action']}")
    verdict("热更新", "library-live Ed25519 签名清单真验签+通道/策略判定；真下载安装走正式包门（网关 status 见 gateway 段）"
            if ok1 and ok2 else "缺陷")


def lib_i18n(root):
    path = REPO / "frontend/src/workbench/locales/en.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    cjk = re.compile(r"[一-鿿]")
    values_cjk = [k for k, v in data.items() if cjk.search(str(v))]
    samples = {k: data.get(k) for k in ("保存", "取消", "设置")
               if k in data}
    ok = check("国际化", "en_dictionary_parses_no_cjk_values",
               len(data) >= 4303 and not values_cjk
               and all(isinstance(v, str) and v for v in data.values()),
               f"entries={len(data)} values_with_cjk={len(values_cjk)} "
               f"samples={samples} 全覆盖门需 ui2 面（界面片），"
               "第二语言 i18next 为触发项")
    verdict("国际化", "library-live 英文词典真解析（只读未改界面）；第二语言触发待 i18next"
            if ok else "缺陷")


def lib_code_review_lib(root):
    from src.ai import code_graph as cg
    status = cg.status("space-stock16-none", base=root / "codegraph")
    exc = raises(lambda: cg.build("space-stock16-none",
                                  str(root), base=root / "codegraph"),
                 Exception)
    ok = check("代码审查", "code_graph_status_honest_build_refused_unavailable",
               status["engine"] == "graphify"
               and status["built"] is False
               and (status["available"] is True or exc is not None),
               f"status={status} build_exc={type(exc).__name__ if exc else None}:"
               f"{str(exc)[:120] if exc else ''} "
               "graphify extra 未装时诚实不可用不编图谱")
    verdict("代码审查", "library-live+gateway code-graph 状态真查；graphify 未装触发（装 codegraph extra 后建图）"
            if ok else "缺陷")


def lib_auto_test(root):
    tests = ["tests/test_tech20_candidates.py",
             "tests/test_sandbox_restricted_python.py"]
    cmd = [sys.executable, "-m", "pytest", "-q", "--noconftest",
           "-p", "no:cacheprovider",
           *[str(REPO / t) for t in tests]]
    env = dict(os.environ, TMPDIR="/tmp",
               PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(cmd, cwd=str(REPO), env=env,
                          capture_output=True, text=True, timeout=900)
    lines = (proc.stdout + proc.stderr).strip().splitlines()
    summary = [ln for ln in lines if "passed" in ln or "failed" in ln]
    ok = check("自动测试", "pytest_subset_real_run",
               proc.returncode == 0 and bool(summary),
               f"rc={proc.returncode} summary={summary[-1:] }")
    verdict("自动测试", "library-live pytest 子集真跑（tech20+sandbox）"
            if ok else "缺陷")


# ---------------------------------------------------------------- 网关真调用
class Client:
    def __init__(self, base):
        self.base = base
        self.token = None

    def req(self, method, path, body=None, token="__default__",
            timeout=120):
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Content-Type": "application/json"}
        tok = self.token if token == "__default__" else token
        if tok:
            headers["Authorization"] = "Bearer " + tok
        last = None
        for attempt in range(4):
            r = urllib.request.Request(self.base + path, data=data,
                                       method=method, headers=headers)
            try:
                with urllib.request.urlopen(r, timeout=timeout) as resp:
                    return resp.status, _maybe_json(
                        resp.read().decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                return e.code, _maybe_json(
                    e.read().decode("utf-8", "replace"))
            except (urllib.error.URLError, ConnectionError, OSError) as e:
                last = e
                time.sleep(3 * (attempt + 1))
        raise last


def _maybe_json(raw):
    try:
        return json.loads(raw or "{}")
    except json.JSONDecodeError:
        return raw


def find_id(obj):
    if isinstance(obj, dict):
        for k in ("id", "space_id", "company_id", "bot_id"):
            if obj.get(k):
                return str(obj[k])
        for v in obj.values():
            r = find_id(v)
            if r:
                return r
    if isinstance(obj, list):
        for v in obj:
            r = find_id(v)
            if r:
                return r
    return None


def gateway_section(args, root):
    data, ws = root / "gw-data", root / "gw-ws"
    data.mkdir()
    ws.mkdir()
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    env = dict(os.environ)
    env.update({
        "APP_ENV": "development", "HOST": "127.0.0.1",
        "PORT": str(port), "LOG_LEVEL": "warning", "TMPDIR": "/tmp",
        "PYTHONDONTWRITEBYTECODE": "1",
        "JARVIS_DATA_DIR": str(data),
        "JARVIS_WORKSPACE_ROOT": str(ws),
        "JARVIS_PORT_AUTO_SWITCH": "0",
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(data / "human_identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": secrets.token_hex(32),
        "JARVIS_AUTH_SECRETS_FILE": str(data / "auth_secrets.json"),
        "JARVIS_MODEL_CONFIG_DB": str(data / "model_registry.sqlite3"),
        "JARVIS_MODEL_CONFIG_KEY_FILE": str(data / "model_key.bin"),
        "CONVERSATION_DB_PATH": str(data / "conversation_store.sqlite3"),
        "PERSONAL_CONTEXT_DB_PATH": str(data / "personal_context.sqlite3"),
        "JARVIS_KNOWLEDGE_DB": str(data / "knowledge.sqlite3"),
        "JARVIS_KNOWLEDGE_FILES_DIR": str(data / "knowledge-files"),
        "AUDIT_DB_PATH": str(data / "audit.sqlite3"),
        "JARVIS_JWT_REVOCATION_DB": str(data / "revocations.sqlite3"),
        "JARVIS_PERMISSION_CENTER_DB": str(data / "permission_center.db"),
        "JARVIS_METRICS_TOKEN": "stock16-metrics-token",
    })
    log_path = root / "gateway.log"
    log = open(log_path, "wb")
    t0 = time.time()
    proc = subprocess.Popen([sys.executable, "-m", "src.gateway"],
                            cwd=str(REPO), env=env, stdout=log,
                            stderr=subprocess.STDOUT,
                            start_new_session=True)
    cli = Client(f"http://127.0.0.1:{port}")
    try:
        _gateway_run(args, cli, port, t0, proc, log_path)
    finally:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except Exception:
            pass
        try:
            proc.wait(timeout=20)
        except Exception:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                pass
        log.close()
        if any(not r["ok"] for r in RESULTS):
            print("--- gateway log tail ---")
            print(log_path.read_text(errors="replace")[-4000:])


def _gateway_run(args, cli, port, t0, proc, log_path):
    health = None
    deadline = time.time() + args.boot_timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        try:
            st, body = cli.req("GET", "/v1/health", timeout=5,
                               token=None)
            if st == 200:
                health = body
                break
        except Exception:
            pass
        time.sleep(0.5)
    if not check("harness", "gateway_boot_health", health is not None,
                 f"port={port} boot={round(time.time() - t0, 1)}s "
                 f"exit={proc.poll()}"):
        return
    st, sess = cli.req("POST", "/v1/auth/local-session", {}, token=None)
    cli.token = (dig(sess, "token") or dig(sess, "access_token")
                 or dig(sess, "session", "token"))
    check("harness", "local_session", st == 200 and bool(cli.token),
          f"status={st}")
    spaces = {}
    for tag in ("A", "B"):
        st, comp = cli.req(
            "POST", "/v1/companies",
            {"name": f"存量16公司{tag}-{secrets.token_hex(3)}"})
        cid = dig(comp, "company", "company_id") or find_id(comp)
        st2, sp = (cli.req("GET", f"/v1/companies/{cid}/space")
                   if cid else (0, {}))
        sid = (dig(sp, "space", "space_id")
               or dig(comp, "company", "space_id"))
        spaces[tag] = (cid, sid)
        check("harness", f"create_space_{tag}",
              st == 201 and bool(cid) and bool(sid), f"space={sid}")
    (_ca, sid_a), (_cb, sid_b) = spaces["A"], spaces["B"]

    # 权限负例 401/404/422
    st1, _ = cli.req("GET",
                     f"/v1/tech-cluster/overview?space_id={sid_a}",
                     token=None)
    st2, _ = cli.req("GET",
                     "/v1/tech-cluster/overview?space_id=nope-stock16")
    st3, _ = cli.req("POST", "/v1/knowledge/enterprise/search",
                     {"query": ""})
    check("权限门", "unauth401_fake_space404_empty_query422",
          st1 in (401, 403) and st2 == 404 and st3 == 422,
          f"statuses={st1}/{st2}/{st3}")

    st, ov = cli.req("GET",
                     f"/v1/tech-cluster/overview?space_id={sid_a}")
    retained = {x.get("key") for x in dig(ov, "retained") or []}
    check("总览", "overview_retained13_registered",
          st == 200 and {"performance_tuning", "dr_drill",
                         "offline_sync", "plugin_sandbox", "tracing",
                         "chaos_test", "data_migration",
                         "message_queue", "fulltext_search",
                         "vector_search", "checkpoint_resume",
                         "hot_update", "i18n"} <= retained,
          f"status={st} retained={sorted(retained)}")

    # 全文+向量：企业知识库真入库真搜，跨 Space 不可见
    st, doc = cli.req(
        "POST",
        f"/v1/knowledge/enterprise/documents/text?space_id={sid_a}",
        {"text": "甲公司机密制度全文：报销须双人复核，供应商准入须审计。",
         "title": "甲制度", "doc_key": "policy-stock16",
         "visibility": "enterprise",
         "category_id": "cat_enterprise"})
    ok_ingest = check("全文搜索", "gateway_enterprise_ingest",
                      st == 201, f"status={st} doc={find_id(doc)}")
    st, hit = cli.req(
        "POST",
        f"/v1/knowledge/enterprise/search?space_id={sid_a}",
        {"query": "甲公司机密制度报销复核", "top_k": 5})
    hit_text = json.dumps(hit, ensure_ascii=False)
    st_b, hit_b = cli.req(
        "POST",
        f"/v1/knowledge/enterprise/search?space_id={sid_b}",
        {"query": "甲公司机密制度报销复核", "top_k": 5})
    hit_b_text = json.dumps(hit_b, ensure_ascii=False)
    st_s, kstatus = cli.req(
        "GET", f"/v1/knowledge/enterprise/status?space_id={sid_a}")
    ok_search = check(
        "全文搜索", "gateway_search_hit_cross_space_invisible",
        st == 200 and "甲制度" in hit_text
        and st_b == 200 and "甲制度" not in hit_b_text
        and "机密制度全文" not in hit_b_text,
        f"statuses={st}/{st_b} kb_status={json.dumps(kstatus, ensure_ascii=False)[:300]}")
    if ok_ingest and ok_search:
        prev = ITEMS.get("全文搜索", "")
        verdict("全文搜索", prev + "；gateway-live 企业面真入库真搜+跨Space隔离")
        verdict("向量搜索", ITEMS.get("向量搜索", "")
                + "；gateway-live 同面检索（本地向量后端）")

    # 代码审查网关面
    st, cg = cli.req("GET", f"/v1/code-graph/status?space_id={sid_a}")
    st2, _ = cli.req("GET", "/v1/code-graph/status?space_id=nope-x")
    st3, _ = cli.req("GET",
                     f"/v1/code-graph/status?space_id={sid_a}",
                     token=None)
    ok_cg = check("代码审查", "gateway_code_graph_status_negatives",
                  st == 200 and dig(cg, "engine") == "graphify"
                  and st2 == 404 and st3 in (401, 403),
                  f"statuses={st}/{st2}/{st3} body={cg}")
    if ok_cg:
        verdict("代码审查", ITEMS.get("代码审查", "")
                + "；gateway-live status+404/401 负例")

    # 热更新网关面：只读 status，不触发真升级
    st, up = cli.req("GET", "/v1/upgrade/status")
    st2, _ = cli.req("GET", "/v1/upgrade/status", token=None)
    ok_up = check("热更新", "gateway_upgrade_status_readonly",
                  st == 200 and st2 in (401, 403),
                  f"statuses={st}/{st2} "
                  f"keys={sorted(up)[:12] if isinstance(up, dict) else up}")
    if ok_up:
        verdict("热更新", ITEMS.get("热更新", "")
                + "；gateway-live upgrade status 只读")

    # 服务器监控：health/ready/metrics 真抓，metrics 令牌 fail-closed
    st_h, _ = cli.req("GET", "/v1/health", token=None)
    st_r, ready = cli.req("GET", "/v1/ready", token=None)
    st_m, met = cli.req("GET", "/v1/metrics/prometheus",
                        token="stock16-metrics-token")
    st_bad, _ = cli.req("GET", "/v1/metrics/prometheus",
                        token="wrong-token")
    st_none, _ = cli.req("GET", "/v1/metrics/prometheus", token=None)
    met_text = met if isinstance(met, str) else json.dumps(met)
    ok_mon = check(
        "服务器监控", "health_ready_metrics_live_token_fail_closed",
        st_h == 200 and st_r in (200, 503) and st_m == 200
        and bool(met_text.strip())
        and st_bad in (401, 403) and st_none in (401, 403),
        f"statuses=h{st_h}/r{st_r}/m{st_m}/bad{st_bad}/none{st_none} "
        f"metrics_bytes={len(met_text)} "
        f"ready_keys={sorted(ready)[:10] if isinstance(ready, dict) else ready}")
    verdict("服务器监控", "gateway-live health/ready/metrics 真抓+令牌 fail-closed"
            if ok_mon else "缺陷")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--skip-gateway", action="store_true")
    ap.add_argument("--skip-pytest", action="store_true")
    ap.add_argument("--boot-timeout", type=float, default=600)
    args = ap.parse_args()
    root = Path(tempfile.mkdtemp(prefix="jarvis-stock16-e2e-"))
    os.environ.setdefault("AUDIT_DB_PATH", str(root / "audit.sqlite3"))
    lib_root = root / "lib"
    lib_root.mkdir()
    sections = [
        ("性能调优", lib_performance), ("灾备演练", lib_dr),
        ("离线同步", lib_sync), ("插件沙箱", lib_sandbox),
        ("链路追踪", lib_tracing), ("混沌测试", lib_chaos),
        ("数据迁移", lib_migration), ("消息队列", lib_queue),
        ("全文搜索", lib_fulltext_lib), ("向量搜索", lib_vector),
        ("断点恢复", lib_checkpoint), ("热更新", lib_hot_update),
        ("国际化", lib_i18n), ("代码审查", lib_code_review_lib),
    ]
    if not args.skip_pytest:
        sections.append(("自动测试", lib_auto_test))
    else:
        verdict("自动测试", "本跑跳过（--skip-pytest）")
    for item, fn in sections:
        try:
            fn(lib_root)
        except Exception as exc:  # noqa: BLE001 - 逐项隔离，一项崩不拖全场
            check(item, "uncaught_exception", False, repr(exc))
            verdict(item, "缺陷（未捕获异常）")
    if not args.skip_gateway:
        try:
            gateway_section(args, root)
        except Exception as exc:  # noqa: BLE001
            check("harness", "gateway_uncaught_exception", False,
                  repr(exc))
    else:
        verdict("服务器监控", "本跑跳过网关（--skip-gateway）")
    passed = sum(1 for r in RESULTS if r["ok"])
    summary = {"passed": passed, "failed": len(RESULTS) - passed,
               "total": len(RESULTS), "items": ITEMS,
               "results": RESULTS,
               "data_root": str(root) if args.keep else "(removed)"}
    print(json.dumps({"passed": passed, "failed": summary["failed"],
                      "total": len(RESULTS), "items": ITEMS},
                     ensure_ascii=False))
    if args.evidence:
        Path(args.evidence).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8")
    if not args.keep:
        shutil.rmtree(root, ignore_errors=True)
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
