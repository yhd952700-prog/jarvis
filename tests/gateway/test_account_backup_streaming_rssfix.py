"""R4 RSS 修复回归测试：备份导出流式化。

根因（2026-11-25 实锤）：备份导出把整库读成 Python dict 清单再多次
json.dumps + 加密 + base64，单次峰值约 289MB；两个导出并发时峰值叠加、
arena 滞留致网关 RSS 持续爬升直至 OOM（复现：60 行轻测 12 分钟内
153MB → 1,446MB；去备份对照仅 382MB）。

本文件钉住三点：
1. 流式导出与旧版整表导出解密后内容完全一致（行集合、清单、bytes 核算）；
2. 流式收集的内存峰值远低于旧版整表收集；
3. 两个导出并发时串行化、不死锁、结果都正确。
"""

from __future__ import annotations

import json
import sqlite3
import tracemalloc

import pytest

PASSPHRASE = "backup-passphrase-123"


@pytest.fixture()
def _env(monkeypatch, tmp_path):
    """每个"实例"一套独立路径；切换目录即切换实例（与
    test_account_backup_stores.py 同款隔离）。"""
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


def _seed_mixed_fixture(_env):
    """多主体混合夹具：member1/member2/root1 各有记忆与会话，另有
    不归属任何人的公开内核行与画像行（self 导出必须排除、all 导出必须带走）。"""
    from src.kernels.identity import get_identity_manager

    _env("source")
    manager = get_identity_manager()
    manager.register_root_account("root1", permissions={"*"})
    manager.register_self_service_account("member1")
    manager.register_self_service_account("member2")

    from src.gateway import account_memory

    with account_memory._connect() as connection:  # noqa: SLF001 - 测试直写库
        connection.executemany(
            "INSERT INTO account_memory_entries "
            "(id, owner, text, source, tags, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("mem-1", "member1", "成员偏好：先给结论 🧭", "user", "[]", "2026-11-07T10:00:00+00:00"),
                ("mem-2", "member2", "member2 的偏好", "user", "[]", "2026-11-07T10:00:00+00:00"),
                ("mem-3", "member1", "第二条", "user", "[]", "2026-11-07T11:00:00+00:00"),
            ],
        )
        connection.execute(
            "INSERT INTO account_memory_custody "
            "(owner, enabled, updated_at, updated_by) VALUES (?, ?, ?, ?)",
            ("member1", 1, "2026-11-07T10:00:00+00:00", "root1"),
        )
        connection.commit()

    from src.ai.conversation_store import get_conversation_store

    store = get_conversation_store()
    store.append("jarvis-member1-sess", 1, "user", "帮我看看这段代码")
    store.append("jarvis-member1-sess", 1, "assistant", "先给结论：问题在边界判断")
    store.append("jarvis-member2-sess", 1, "user", "member2 的问题")
    store.append("jarvis-root1-sess", 1, "user", "根的问题")
    store.append("other-principal", 1, "user", "不归属任何人的会话")

    # 内核记忆行：键里带账号的归该账号；无账号标记的只在 all 导出出现。
    from src.gateway.account_backup import _kernel_memory_db_path

    with sqlite3.connect(_kernel_memory_db_path()) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS memory_entries "
            "(key_hash TEXT, entry_id TEXT, key TEXT, value TEXT, tier TEXT, "
            "scope TEXT, created_at TEXT, expires_at TEXT, tags TEXT, "
            "correlation_id TEXT, access_count INTEGER, last_accessed TEXT, "
            "provenance TEXT)"
        )
        connection.executemany(
            "INSERT INTO memory_entries (key_hash, entry_id, key, value, tier, scope, "
            "created_at, expires_at, tags, correlation_id, access_count, "
            "last_accessed, provenance) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                ("h1", "k1", "member1:note-1", "v1", "MID_TERM", "user", "2026-11-07", None, "[]", None, 0, None, None),
                ("h2", "k2", "jarvis-member2-note", "v2", "MID_TERM", "user", "2026-11-07", None, "[]", None, 0, None, None),
                ("h3", "k3", "public-note", "v3", "MID_TERM", "user", "2026-11-07", None, "[]", None, 0, None, None),
            ],
        )
        connection.commit()

    # 画像行：principal_id 直写或 user- 前缀；other 不归属任何人。
    from src.gateway.account_backup import _personal_context_db_path

    with sqlite3.connect(_personal_context_db_path()) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS profile_preferences "
            "(principal_id TEXT, key TEXT, value_json TEXT, confidence REAL, "
            "source TEXT, updated_at TEXT)"
        )
        connection.executemany(
            "INSERT INTO profile_preferences "
            "(principal_id, key, value_json, confidence, source, updated_at) "
            "VALUES (?,?,?,?,?,?)",
            [
                ("member1", "lang", '"zh"', 0.9, "user", "2026-11-07"),
                ("user-member2", "lang", '"en"', 0.9, "user", "2026-11-07"),
                ("other", "lang", '"fr"', 0.9, "user", "2026-11-07"),
            ],
        )
        connection.commit()
    return manager


def test_streaming_export_matches_legacy_payload(_env):
    """流式导出解密后与旧版整表导出内容完全一致（self 与 all 双口径）。"""
    from src.gateway import account_backup as ab
    from src.kernels.identity import _backup

    manager = _seed_mixed_fixture(_env)

    # 旧版口径：直接调 _collect_stores（整表物化）作对照。
    # 注意：ensure_legacy_memory_migrated() 是一次性迁移——首次调用报
    # migrated=3（3 条内核行被迁入账号记忆库），此后调用报 0。旧版两次
    # 连续调用同样如此，与流式化无关；比较时把 migrated 归一化掉。
    old_self = ab._collect_stores(("member1",), False)
    assert old_self["manifest"]["kernel_memory"]["migrated"] == 3
    new_self = ab.export_bundle(
        actor="member1",
        scope="self",
        passphrase=PASSPHRASE,
        subtree=("member1",),
        is_root=False,
    )
    assert new_self["manifest"]["stores"]["kernel_memory"]["migrated"] == 0

    def _without_migrated(manifest):
        import copy

        m = copy.deepcopy(manifest)
        m["kernel_memory"].pop("migrated", None)
        return m

    assert _without_migrated(new_self["manifest"]["stores"]) == _without_migrated(
        old_self["manifest"]
    )
    dec_self = _backup.decrypt_bundle(new_self["bundle"], PASSPHRASE)
    assert dec_self["memory"] == old_self["payload"]["memory"]
    assert dec_self["conversations"] == old_self["payload"]["conversations"]
    assert dec_self["kernel_memory"] == old_self["payload"]["kernel_memory"]
    assert dec_self["personal_context"] == old_self["payload"]["personal_context"]
    # self 只带 member1：2 轮会话、1 条内核行、1 条画像行。账号记忆条数不
    # 在此硬编码——一次性迁移会把 member1 的内核行并进账号记忆库（2→3），
    # 新旧两路的清单一致性已由上面的 manifest 相等断言覆盖。
    assert new_self["manifest"]["stores"]["conversation"]["turns"] == 2
    assert new_self["manifest"]["stores"]["kernel_memory"]["entries"] == 1
    assert new_self["manifest"]["stores"]["personal_context"]["tables"][
        "profile_preferences"
    ] == 1

    old_all = ab._collect_stores(("root1", "member1", "member2"), True)
    new_all = ab.export_bundle(
        actor="root1",
        scope="all",
        passphrase=PASSPHRASE,
        subtree=manager.subtree_principals("root1"),
        is_root=True,
    )
    # 迁移已在 self 轮跑过，两边 migrated 均为 0，可直接比。
    assert new_all["manifest"]["stores"] == old_all["manifest"]
    dec_all = _backup.decrypt_bundle(new_all["bundle"], PASSPHRASE)
    assert dec_all["memory"] == old_all["payload"]["memory"]
    assert dec_all["conversations"] == old_all["payload"]["conversations"]
    assert dec_all["kernel_memory"] == old_all["payload"]["kernel_memory"]
    assert dec_all["personal_context"] == old_all["payload"]["personal_context"]
    # all 带走全部：公开内核行与 other 画像行也在内（other 会话行除外，
    # 它不归属任何账号——与旧版行为一致）。
    assert new_all["manifest"]["stores"]["kernel_memory"]["entries"] == 3
    assert new_all["manifest"]["stores"]["conversation"]["turns"] == 4


def test_streaming_export_bytes_accounting_matches_legacy(_env):
    """manifest["bytes"] 与旧版 store_bytes 核算逐字节一致。"""
    from src.gateway import account_backup as ab

    _seed_mixed_fixture(_env)
    old = ab._collect_stores(("member1",), False)
    goals = ab._collect_goals(("member1",), False, legacy_owner="member1")
    knowledge = ab._collect_knowledge(("member1",), False)
    workbench = ab._collect_workbench(("member1",), False)
    knowledge_enterprise = ab._collect_knowledge_enterprise(("member1",), False)
    expected = (
        len(json.dumps(old["payload"], ensure_ascii=False).encode("utf-8"))
        + len(json.dumps(goals["payload"], ensure_ascii=False).encode("utf-8"))
        + len(json.dumps(knowledge["payload"], ensure_ascii=False).encode("utf-8"))
        + len(json.dumps(workbench["payload"], ensure_ascii=False).encode("utf-8"))
        + len(
            json.dumps(
                knowledge_enterprise["payload"], ensure_ascii=False
            ).encode("utf-8")
        )
    )
    exported = ab.export_bundle(
        actor="member1",
        scope="self",
        passphrase=PASSPHRASE,
        subtree=("member1",),
        is_root=False,
    )
    # 夹具工作区为空，files 字节为 0，manifest bytes 即 store_bytes。
    assert exported["manifest"]["bytes"] == expected


def test_streaming_collect_peak_far_below_legacy(_env):
    """20k 轮会话上流式收集的内存峰值远低于旧版整表收集。"""
    from src.gateway import account_backup as ab

    _seed_mixed_fixture(_env)
    from src.ai.conversation_store import get_conversation_store

    store = get_conversation_store()
    with sqlite3.connect(store.db_path) as connection:
        connection.executemany(
            "INSERT INTO conversation_turns "
            "(seq, principal_id, turn, role, content, created_at) "
            "VALUES (?,?,?,?,?,?)",
            [
                (
                    100000 + i,
                    "jarvis-member1-bulk",
                    1,
                    "user" if i % 2 == 0 else "assistant",
                    "批量轮次内容 " + "填充文本" * 40 + f" #{i} 🧭",
                    "2026-11-07T10:00:00+00:00",
                )
                for i in range(20000)
            ],
        )
        connection.commit()

    tracemalloc.start()
    try:
        old = ab._collect_stores(("member1",), False)
        _, old_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert old["manifest"]["conversation"]["turns"] == 20002

    import tempfile

    tracemalloc.start()
    try:
        # 注意：必须写进真实文件——写进 BytesIO 会把整包 JSON 攒在内存里，
        # 恰好抵消流式化的意义（首次写此测试时即因此误测出 15.8MB 峰值）。
        with tempfile.TemporaryDirectory() as tmp:
            payload_path = tmp + "/payload.json"
            with open(payload_path, "wb") as fh:
                fh.write(b"{")
                manifest = ab._stream_stores_sections(fh, ("member1",), False)
                fh.write(b"}")
        _, new_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert manifest["conversation"]["turns"] == 20002
    # 流式峰值须不到旧版的五分之一（旧版整表 dict + 行清单；新版只剩当前块）。
    assert new_peak * 5 < old_peak, f"new_peak={new_peak} old_peak={old_peak}"
    # 绝对值亦须有界：20k 轮上流式收集峰值不超过 5MB。
    assert new_peak < 5 * 1024 * 1024, f"new_peak={new_peak}"


def test_concurrent_exports_serialize_and_succeed(_env):
    """两个导出并发时串行化、不死锁、结果都正确（_EXPORT_LOCK）。"""
    from concurrent.futures import ThreadPoolExecutor

    from src.gateway import account_backup as ab

    _seed_mixed_fixture(_env)
    # 先跑一次迁移，让两次并发导出的 migrated 口径一致（与锁无关的一次性行为）。
    from src.gateway import account_memory

    account_memory.ensure_legacy_memory_migrated()

    def _run():
        # 两次都强制 full：默认 mode=auto 下后一次是 diff（清单只含变过行），
        # 本测试的意图是并发导出串行化且结果都正确（同口径全量对比）。
        return ab.export_bundle(
            actor="member1",
            scope="self",
            passphrase=PASSPHRASE,
            subtree=("member1",),
            is_root=False,
            mode="full",
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = list(pool.map(lambda _: _run(), range(2)))
    assert a["manifest"]["stores"] == b["manifest"]["stores"]
    assert a["manifest"]["stores"]["conversation"]["turns"] == 2
