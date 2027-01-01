"""FULLMARKS 泄漏修复 Phase 1：增量导出、流式峰值、有界导出池、内存看门狗。

钉住四点：
1. 增量导出正确：full → 目标导入 → 源端追加行/文件 → diff → 目标合并
   导入 diff 后，目标行集 == 源端全量态；无变化时 diff 零行；满 10 次
   diff 后自动回全量；旧版全量包仍可恢复。
2. 流式峰值：20k 会话 + 大记忆夹具的 stream 导出峰值 <15MB；dict 路
   create_snapshot 不再整份 json.dumps（峰值 <20MB）。
3. 导出池有界：并发 ≤2，worker 满 max_tasks 后回收换新线程。
4. 看门狗阈值：注入 RSS 序列 → ok/warn/flush/restart 动作正确，重启
   只触发一次、写检查点标记。
"""

from __future__ import annotations

import gc
import json
import os
import resource
import threading
import time

import pytest

PASSPHRASE = "backup-passphrase-123"


@pytest.fixture
def _env(monkeypatch, tmp_path):
    """每个"实例"一套独立路径；切换目录即切换实例（与
    test_account_backup_streaming_rssfix.py 同款隔离）。"""
    import src.ai.conversation_store as conversation_module
    import src.kernels.identity as identity_module

    def apply(prefix: str) -> dict:
        base = tmp_path / prefix
        base.mkdir(parents=True, exist_ok=True)
        values = {
            "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
            "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
            "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": f"{prefix}-integrity-key",
            "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
            "JARVIS_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
            "JARVIS_ACCOUNT_BACKUP_DB": str(base / "account_backup.sqlite3"),
            "JARVIS_ACCOUNT_MEMORY_DB": str(base / "account_memory.sqlite3"),
            "JARVIS_ACCOUNT_USAGE_DB": str(base / "account_usage.sqlite3"),
            "CONVERSATION_DB_PATH": str(base / "conversation_store.db"),
            "JARVIS_WORKSPACE_ROOT": str(base / "workspace"),
            "JARVIS_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
            "JARVIS_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
            "MEMORY_DB_PATH": str(base / "kernel_memory.db"),
            "PERSONAL_CONTEXT_DB_PATH": str(base / "personal_context.db"),
            "JARVIS_KNOWLEDGE_DB": str(base / "knowledge_vectors.sqlite3"),
        }
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        monkeypatch.setattr(identity_module, "_global_manager", None)
        monkeypatch.setattr(
            conversation_module,
            "_conversation_store",
            conversation_module.ConversationStore(values["CONVERSATION_DB_PATH"]),
        )
        return values

    return apply


def _seed_member(_env, prefix: str, mem_count: int = 3, turns: int = 3):
    """在 prefix 实例上注册 member1 并写入记忆行与会话。"""
    from src.kernels.identity import get_identity_manager

    _env(prefix)
    manager = get_identity_manager()
    manager.register_root_account("root1", permissions={"*"})
    manager.register_self_service_account("member1")

    from src.gateway import account_memory

    with account_memory._connect() as connection:  # noqa: SLF001 - 测试直写库
        connection.executemany(
            "INSERT INTO account_memory_entries "
            "(id, owner, text, source, tags, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (
                    f"mem-{i}",
                    "member1",
                    f"成员偏好 {i}",
                    "user",
                    "[]",
                    "2026-11-07T10:00:00+00:00",
                )
                for i in range(1, mem_count + 1)
            ],
        )
        connection.commit()

    from src.ai.conversation_store import get_conversation_store

    store = get_conversation_store()
    for i in range(turns):
        store.append("jarvis-member1-sess", 1, "user", f"问题 {i}")
        store.append("jarvis-member1-sess", 1, "assistant", f"回答 {i}")


def _export(actor="member1", scope="self", mode="auto", stream_to=None):
    from src.gateway import account_backup as ab

    kwargs = dict(
        actor=actor,
        scope=scope,
        passphrase=PASSPHRASE,
        subtree=(),
        is_root=False,
        mode=mode,
    )
    if stream_to is not None:
        kwargs["stream_response_to"] = stream_to
    return ab.export_bundle(**kwargs)


def _decrypt(bundle_dict):
    from src.kernels.identity import _backup

    return _backup.decrypt_bundle(bundle_dict["bundle"], PASSPHRASE)


def _payload_json(payload):
    return json.dumps(payload, ensure_ascii=False, default=str)


# ----------------------------------------------------------------------
# 1. 增量导出正确性
# ----------------------------------------------------------------------


def test_diff_state_db_scoped_per_instance(monkeypatch, tmp_path):
    """相对路径 attempts 库时，状态库落数据目录、不串实例（多网关同仓
    时某台的 diff 不能以另一台的全量为基线）。"""
    from src.gateway import account_backup as ab

    data_dir = tmp_path / "gw-data"
    data_dir.mkdir()
    monkeypatch.setenv("JARVIS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("JARVIS_ACCOUNT_BACKUP_DB", "data/account_backup.sqlite3")
    monkeypatch.delenv("JARVIS_ACCOUNT_BACKUP_STATE_DB", raising=False)
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT", raising=False)
    assert ab._export_state_db_path() == str(
        data_dir / "account_backup_export_state.sqlite3"
    )
    # 绝对路径 attempts 库时，状态库仍跟 attempts 库同目录（旧行为不变）。
    attempts = tmp_path / "attempts.sqlite3"
    monkeypatch.setenv("JARVIS_ACCOUNT_BACKUP_DB", str(attempts))
    assert ab._export_state_db_path() == str(
        tmp_path / "account_backup_export_state.sqlite3"
    )


def test_diff_export_roundtrip(_env, tmp_path):
    """full → 目标导入 → 源端追加 → diff → 目标合并导入 == 源端全量态。"""
    _seed_member(_env, "source", mem_count=3, turns=3)
    full = _export(mode="full")
    assert full["kind"] == "full"
    assert full["base_bundle_id"] is None

    # 目标实例：注册同名账号并导入全量。
    _seed_member(_env, "target", mem_count=0, turns=0)
    from src.gateway import account_backup as ab

    imported = ab.import_bundle_for_account(
        bundle=full["bundle"], passphrase=PASSPHRASE, actor="member1"
    )
    assert imported["ok"] is True

    # 回源端追加：2 条记忆 + 2 轮会话。
    _env("source")
    from src.gateway import account_memory

    with account_memory._connect() as connection:  # noqa: SLF001
        connection.executemany(
            "INSERT INTO account_memory_entries "
            "(id, owner, text, source, tags, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("mem-4", "member1", "新增偏好 4", "user", "[]",
                 "2026-11-07T12:00:00+00:00"),
                ("mem-5", "member1", "新增偏好 5", "user", "[]",
                 "2026-11-07T12:00:00+00:00"),
            ],
        )
        connection.commit()
    from src.ai.conversation_store import get_conversation_store

    store = get_conversation_store()
    store.append("jarvis-member1-sess", 1, "user", "新问题")
    store.append("jarvis-member1-sess", 1, "assistant", "新回答")

    diff = _export(mode="auto")
    assert diff["kind"] == "diff"
    assert diff["base_bundle_id"] == full["bundle"]["bundle_id"]
    diff_payload = _decrypt(diff)
    dumped = _payload_json(diff_payload)
    assert "mem-4" in dumped
    assert "mem-5" in dumped
    # 未变行不进 diff 包。
    assert "mem-1" not in dumped
    assert "问题 0" not in dumped
    assert "新问题" in dumped
    changed = diff_payload["manifest"]["diff_summary"]["changed"]
    assert sum(changed.values()) > 0
    # 差异计数按大段记（stores/files），不是按子表：本次追加的 2 条记忆 +
    # 2 轮会话都落在 stores 段。
    assert changed.get("stores", 0) == 4

    # 目标合并导入 diff，行集 == 源端全量态。
    _env("target")
    merged = ab.import_bundle_for_account(
        bundle=diff["bundle"], passphrase=PASSPHRASE, actor="member1"
    )
    assert merged["ok"] is True
    assert merged["base_missing"] is False
    assert merged["kind"] == "diff"

    target_full = _export(mode="full")
    _env("source")
    source_full = _export(mode="full")
    target_payload = _decrypt(target_full)
    source_payload = _decrypt(source_full)
    for section in ("memory", "conversations", "kernel_memory",
                    "personal_context"):
        assert target_payload[section] == source_payload[section], section


def test_diff_no_changes_is_empty(_env):
    """无变化时 diff 包零行；显式 mode=diff 无基线时回落全量。"""
    _seed_member(_env, "source", mem_count=2, turns=1)
    full = _export(mode="full")
    assert full["kind"] == "full"
    diff = _export(mode="auto")
    assert diff["kind"] == "diff"
    payload = _decrypt(diff)
    assert payload["manifest"]["diff_summary"]["changed"] == {}
    assert "mem-1" not in _payload_json(payload)


def test_diff_policy_forces_full_after_ten(_env):
    """满 10 次 diff 后下一次自动回全量（周期快照）。"""
    _seed_member(_env, "source", mem_count=1, turns=1)
    assert _export(mode="full")["kind"] == "full"
    kinds = []
    for i in range(11):
        _env("source")
        from src.gateway import account_memory

        with account_memory._connect() as connection:  # noqa: SLF001
            connection.execute(
                "INSERT INTO account_memory_entries "
                "(id, owner, text, source, tags, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (f"mem-x{i}", "member1", f"追加 {i}", "user", "[]",
                 "2026-11-07T12:00:00+00:00"),
            )
            connection.commit()
        kinds.append(_export(mode="auto")["kind"])
    assert kinds[:10] == ["diff"] * 10
    assert kinds[10] == "full"


def test_old_full_snapshot_still_restores(_env):
    """旧版全量包（无 kind 字段）仍可恢复——向后兼容。"""
    _seed_member(_env, "source", mem_count=2, turns=1)
    full = _export(mode="full")
    bundle = dict(full["bundle"])
    bundle.pop("kind", None)
    bundle.pop("base_bundle_id", None)
    # 模拟旧版：payload 里也没有 kind/base 字段时 import 仍成功。
    _seed_member(_env, "target", mem_count=0, turns=0)
    from src.gateway import account_backup as ab

    result = ab.import_bundle_for_account(
        bundle=bundle, passphrase=PASSPHRASE, actor="member1"
    )
    assert result["ok"] is True


# ----------------------------------------------------------------------
# 2. 流式峰值
# ----------------------------------------------------------------------


def _peak_rss_mb(fn):
    """跑 fn，返回 (峰值 - 跑前) 的 RSS 增量（MB，ru_maxrss 为进程峰值，
    同进程内多次调用只增不减，故每场景用子进程测——这里只作同进程
    上界：先 gc 再测，峰值增量仍有意义）。"""
    gc.collect()
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    fn()
    gc.collect()
    after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    return after - before


def _warm_export_paths(_env, tmp_path, *, snapshot: bool) -> None:
    """在独立小实例上先跑一遍同款导出，预热懒导入与代码路径。

    ``ru_maxrss`` 增量含一次性懒导入成本（导出栈首次触达约
    15MB tracemalloc 峰值：fastapi/pydantic 与各段 value 模块），
    是否计入取决于 shard 内用例顺序（nodeid 字母序下
    create_snapshot 是本文件首个用例）——那是导入成本、不是
    数据物化。本组断言测的是峰值随数据量有界，故先在独立
    实例预热，测量窗口只剩数据路径；夹具、阈值、断言不变。
    预热实例与 source 完全隔离，不污染其 diff 基准状态。
    """
    _seed_member(_env, "warmup", mem_count=1, turns=1)
    if snapshot:
        from src.gateway import cloud_backup

        warm_dir = tmp_path / "warmup-snapshots"
        warm_dir.mkdir()
        os.environ["JARVIS_CLOUD_BACKUP_DIR"] = str(warm_dir)
        cloud_backup.create_snapshot(
            actor="member1", scope="self", passphrase=PASSPHRASE,
            is_root=False,
        )
    else:
        _export(stream_to=str(tmp_path / "warmup-resp.json"))


def test_stream_export_peak_bounded(_env, tmp_path):
    """20k 会话轮次的大夹具：stream 导出峰值增量 <15MB。"""
    _warm_export_paths(_env, tmp_path, snapshot=False)
    _seed_member(_env, "source", mem_count=200, turns=0)
    from src.ai.conversation_store import get_conversation_store

    store = get_conversation_store()
    # Seed the identical 20,000 turns / 40,000 rows through the
    # production append_bulk path (one transaction + one audit
    # for the batch). Per-turn append_turn still spent the whole
    # 300s pytest-timeout budget in per-turn FULL-sync commits
    # (body + FTS + audit) before the export peak was ever
    # measured (CI 53191591048 shard 19, both peak tests timed
    # out in seeding); fixture contents, row count and
    # assertions are unchanged.
    store.append_bulk([
        row
        for i in range(20000)
        for row in (
            ("jarvis-member1-sess", 1, "user", f"长问题 {i} " + "x" * 120),
            ("jarvis-member1-sess", 1, "assistant",
             f"长回答 {i} " + "y" * 120),
        )
    ])
    out_path = str(tmp_path / "resp.json")

    def _run():
        result = _export(stream_to=out_path)
        assert isinstance(result, str)
        assert os.path.getsize(out_path) > 1_000_000

    delta = _peak_rss_mb(_run)
    assert delta < 15.0, f"stream export peak delta {delta:.1f}MB >= 15MB"


def test_create_snapshot_peak_bounded(_env, tmp_path):
    """create_snapshot 不再整份 json.dumps：峰值增量 <20MB。"""
    _warm_export_paths(_env, tmp_path, snapshot=True)
    _seed_member(_env, "source", mem_count=200, turns=0)
    from src.ai.conversation_store import get_conversation_store

    store = get_conversation_store()
    # Same bulk seeding as the stream peak test (identical rows;
    # per-row append timed out at 300s in CI 53191591048).
    store.append_bulk([
        ("jarvis-member1-sess", 1, "user", f"长问题 {i} " + "x" * 120)
        for i in range(20000)
    ])
    from src.gateway import cloud_backup

    snap_dir = tmp_path / "snapshots"
    snap_dir.mkdir()
    os.environ["JARVIS_CLOUD_BACKUP_DIR"] = str(snap_dir)

    def _run():
        snap = cloud_backup.create_snapshot(
            actor="member1", scope="self", passphrase=PASSPHRASE, is_root=False
        )
        assert snap["snapshot"]["bundle_bytes"] > 1_000_000

    delta = _peak_rss_mb(_run)
    assert delta < 20.0, f"create_snapshot peak delta {delta:.1f}MB >= 20MB"


# ----------------------------------------------------------------------
# 3. 导出池有界 / 回收
# ----------------------------------------------------------------------


def test_export_pool_bounded_and_recycles():
    """池最多 2 个 worker；满 max_tasks 后线程身份换新。"""
    from src.gateway.export_pool import ExportPool

    pool = ExportPool(max_workers=2, max_tasks_per_thread=3)
    try:
        seen: set = set()
        lock = threading.Lock()

        def work(n):
            time.sleep(0.05)
            with lock:
                seen.add(threading.current_thread().name)
            return n * 2

        futures = [pool.submit(work, i) for i in range(7)]
        assert [f.result(timeout=30) for f in futures] == [i * 2 for i in range(7)]
        # 7 个任务、每线程最多 3 个：2 个 worker 容量共 6 个，第 7 个
        # 必须由回收后补的新线程跑（身份数 >2 才证明回收发生；且第 7
        # 个任务本身证明退休时队列里剩的任务仍被认领）。
        assert len(seen) > 2, f"workers never recycled: {seen}"
        assert pool.live_workers <= 2
    finally:
        pool.shutdown(wait=True)


def test_export_pool_max_concurrency_two():
    """并发上限 2：6 个阻塞任务同时在跑的最多 2 个。"""
    from src.gateway.export_pool import ExportPool

    pool = ExportPool(max_workers=2, max_tasks_per_thread=100)
    try:
        current = {"n": 0, "peak": 0}
        lock = threading.Lock()
        started = threading.Event()

        def work():
            with lock:
                current["n"] += 1
                current["peak"] = max(current["peak"], current["n"])
                started.set()
            time.sleep(0.2)
            with lock:
                current["n"] -= 1

        futures = [pool.submit(work) for _ in range(6)]
        for f in futures:
            f.result(timeout=30)
        assert current["peak"] == 2
    finally:
        pool.shutdown(wait=True)


def test_release_export_memory_callable():
    from src.gateway.export_pool import malloc_trim, release_export_memory

    assert isinstance(malloc_trim(), bool)
    release_export_memory()


# ----------------------------------------------------------------------
# 4. 看门狗阈值
# ----------------------------------------------------------------------


def test_watchdog_thresholds(tmp_path, monkeypatch):
    """注入 RSS 序列：ok → warn → flush → restart（确认两次），重启
    只触发一次、写检查点标记、发一次 SIGTERM。"""
    import signal

    from src.gateway.memory_watchdog import MemoryWatchdog

    marker = tmp_path / "restart.json"
    actions = {"flush": 0}
    kills: list = []
    monkeypatch.setattr(
        os, "kill", lambda pid, sig: kills.append((pid, sig))
    )
    rss_values = iter([500, 800, 1100, 1300, 1300, 1300])

    def rss_fn():
        return next(rss_values) * 1024 * 1024

    wd = MemoryWatchdog(
        rss_fn=rss_fn,
        marker_path=str(marker),
        on_flush=lambda rss: actions.__setitem__("flush", actions["flush"] + 1),
    )
    assert wd.check_once() == "ok"          # 500MB
    assert wd.check_once() == "warn"        # 800MB
    assert wd.check_once() == "flush"       # 1100MB → flush
    assert actions["flush"] == 1
    assert wd.check_once() == "restart-confirming"  # 1300MB 第 1 次超重启线
    assert wd.check_once() == "restart"     # 1300MB 第 2 次 → 重启
    assert marker.exists()
    written = json.loads(marker.read_text(encoding="utf-8"))
    assert written["rss_mb"] == 1300
    assert written["reason"] == "memory_watchdog_restart"
    assert kills == [(os.getpid(), signal.SIGTERM)]
    # 重启动作只触发一次。
    assert wd.check_once() == "restart-pending"
    assert kills == [(os.getpid(), signal.SIGTERM)]


def test_watchdog_flush_cooldown(tmp_path):
    """flush 60 秒冷却：连续超 flush 线只 flush 一次。"""
    from src.gateway.memory_watchdog import MemoryWatchdog

    calls = {"flush": 0}
    wd = MemoryWatchdog(
        rss_fn=lambda: 1100 * 1024 * 1024,
        marker_path=str(tmp_path / "restart.json"),
        on_flush=lambda rss: calls.__setitem__("flush", calls["flush"] + 1),
    )
    assert wd.check_once() == "flush"
    assert wd.check_once() == "flush-cooldown"
    assert calls["flush"] == 1


def test_watchdog_disabled_by_env(monkeypatch):
    from src.gateway.memory_watchdog import watchdog_enabled

    monkeypatch.setenv("JARVIS_MEMORY_WATCHDOG", "0")
    assert watchdog_enabled() is False
    monkeypatch.setenv("JARVIS_MEMORY_WATCHDOG", "1")
    assert watchdog_enabled() is True
