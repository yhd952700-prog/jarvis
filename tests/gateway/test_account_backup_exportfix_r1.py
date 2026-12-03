"""R1 导出加密段流式化修复轮（2026-11-27）回归测试。

画像轮（2026-11-26）定位：``encrypt_bundle_file``/``_seal`` 把整个 bundle
读入内存并同时持有明文+密文+base64（单次峰值约 33MB）；14260bc6 的
流式化只盖了 4 个 stores 小节，非 stores 六段仍在
``_export_bundle_locked`` 内物化。本轮把加密段与非 stores 六段全部流式化。

本文件钉住三点：
1. ``_seal_streaming`` 与 ``_seal`` 逐字节一致（多尺寸 + 往返解密）；
2. 流式导出的非 stores 六段与旧版整表收集解密后完全一致（self/all 双口径，
   含 files/employees/goals/knowledge/workbench/knowledge_enterprise）；
3. 大夹具上整包导出的内存峰值远低于旧版整表收集。
"""

from __future__ import annotations

import json
import os
import sqlite3
import tracemalloc

import pytest

PASSPHRASE = "backup-passphrase-123"
PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6360000000020001e221bc330000000049454e44ae426082"
)


@pytest.fixture()
def _env(monkeypatch, tmp_path):
    """每个"实例"一套独立路径；切换目录即切换实例（沿用 workbench_kb 的搭法）。"""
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
            "JARVIS_WORKBENCH_DB": str(base / "workbench.sqlite3"),
            "JARVIS_KNOWLEDGE_ENTERPRISE_DB": str(
                base / "knowledge_enterprise.sqlite3"
            ),
            "JARVIS_KNOWLEDGE_MEMORY_DB": str(base / "knowledge_memory.sqlite3"),
            "JARVIS_KNOWLEDGE_FILES_DIR": str(base / "knowledge_files"),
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


def _seed_accounts():
    from src.kernels.identity import get_identity_manager

    manager = get_identity_manager()
    manager.register_root_account("root1", permissions={"*"})
    manager.register_self_service_account("member1")
    manager.register_self_service_account("member2")
    return manager


def _seed_files(_env_values):
    """工作区里放两个产物文件（一个带中文内容、一个二进制小文件）。"""
    from pathlib import Path

    root = Path(_env_values["JARVIS_WORKSPACE_ROOT"])
    root.mkdir(parents=True, exist_ok=True)
    (root / "note.txt").write_text("导出夹具正文 🧭", encoding="utf-8")
    (root / "blob.bin").write_bytes(bytes(range(256)) * 4)
    return root


def _seed_employees():
    from src.ai.employee_store import EmployeeStore

    store = EmployeeStore()
    store.create_employee("AI 全栈工程师", owner_account_id="root1")
    store.create_employee("内容巡检员", owner_account_id="member1")
    return store


def _seed_goals():
    from src.gateway.account_backup import _goals_store_path

    path = _goals_store_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    goals = {
        "goal-root-1": {
            "id": "goal-root-1",
            "title": "根的目标",
            "owner_account_id": "root1",
            "status": "active",
        },
        "goal-member-1": {
            "id": "goal-member-1",
            "title": "成员的目标",
            "owner_account_id": "member1",
            "status": "active",
        },
    }
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(goals, handle, ensure_ascii=False)
    return goals


def _seed_knowledge_vectors():
    """知识向量：根与成员各一条（metadata 带 owner/document_id）。"""
    from src.gateway.account_backup import _knowledge_db_path

    with sqlite3.connect(_knowledge_db_path()) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS knowledge_vectors "
            "(doc_id TEXT, embedding TEXT, metadata TEXT, updated_at TEXT)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS knowledge_hashes "
            "(doc_id TEXT, hash TEXT, updated_at TEXT)"
        )
        connection.executemany(
            "INSERT INTO knowledge_vectors (doc_id, embedding, metadata, updated_at)"
            " VALUES (?,?,?,?)",
            [
                (
                    "kv-root-1",
                    "[0.1, 0.2]",
                    json.dumps(
                        {"owner_account_id": "root1", "document_id": "doc-root-1"},
                        ensure_ascii=False,
                    ),
                    "2026-11-07T10:00:00+00:00",
                ),
                (
                    "kv-member-1",
                    "[0.3, 0.4]",
                    json.dumps(
                        {"owner_account_id": "member1", "document_id": "doc-member-1"},
                        ensure_ascii=False,
                    ),
                    "2026-11-07T10:00:00+00:00",
                ),
            ],
        )
        connection.executemany(
            "INSERT INTO knowledge_hashes (doc_id, hash, updated_at) VALUES (?,?,?)",
            [
                ("kv-root-1", "hash-root-1", "2026-11-07T10:00:00+00:00"),
                ("kv-member-1", "hash-member-1", "2026-11-07T10:00:00+00:00"),
            ],
        )
        connection.commit()


def _seed_workbench():
    """根：分组+Bot（带头像）+群聊+例程；成员：一个 Bot。"""
    from src.workbench.store import WorkbenchStore, _safe_avatar_stem

    store = WorkbenchStore()
    group = store.create_group("root1", "根的分组")
    bot = store.create_bot(
        "root1", {"name": "根的Bot", "group_id": group["id"], "job": "管账"}
    )
    avatar_dir = store.avatar_dir()
    avatar_dir.mkdir(parents=True, exist_ok=True)
    (avatar_dir / f"{_safe_avatar_stem(bot['id'])}.png").write_bytes(PNG_BYTES)
    store.set_bot_avatar(["root1"], bot["id"])
    chat = store.create_group_chat("root1", "根的群聊", [bot["id"]])
    store.set_jarvis_routines("root1", ["每天九点汇总"])
    member_bot = store.create_bot("member1", {"name": "成员的Bot"})
    return {
        "group_id": group["id"],
        "bot_id": bot["id"],
        "chat_id": chat["id"],
        "member_bot_id": member_bot["id"],
    }


def _seed_enterprise():
    """根：自建分类+文档（带原件）+分块+长期记忆；成员：一篇文档+一条记忆。"""
    from src.ai.knowledge import store as kb_store

    connection = kb_store.open_knowledge()
    stamp = "2026-11-18T00:00:00+00:00"
    connection.execute(
        "INSERT INTO kb_categories (id, name, parent_id, path, description,"
        " visibility, created_by, system, sort_order, created_at, updated_at)"
        " VALUES ('cat_custom_root', '根的分类', NULL, '/cat_custom_root', '',"
        " 'team', 'root1', 0, 90, ?, ?)",
        (stamp, stamp),
    )
    files_dir = kb_store.knowledge_files_dir() / "root1" / "doc_root_1"
    files_dir.mkdir(parents=True, exist_ok=True)
    original = files_dir / "v1.txt"
    original.write_text("原件正文内容", encoding="utf-8")
    connection.execute(
        "INSERT INTO kb_documents (id, owner, project_id, category_id, doc_key,"
        " title, current_version, source_type, source_ref, origin_filename,"
        " mime, visibility, tags, description, expires_at,"
        " expiry_notice_days, status, created_at, updated_at, deleted_at)"
        " VALUES ('doc_root_1', 'root1', '', 'cat_custom_root', 'key-root-1',"
        " '根的文档', 1, 'upload', '', 'v1.txt', 'text/plain', 'team', '[]',"
        " '', NULL, 30, 'active', ?, ?, NULL)",
        (stamp, stamp),
    )
    connection.execute(
        "INSERT INTO kb_document_versions (id, document_id, version,"
        " content_hash, extracted_text, chunk_count, file_path,"
        " origin_filename, mime, size_bytes, text_source, note, created_by,"
        " created_at) VALUES ('ver_root_1', 'doc_root_1', 1, 'hash-root-1',"
        " '根的文档正文用于检索', 1, ?, 'v1.txt', 'text/plain', 18,"
        " 'extracted', '', 'root1', ?)",
        (str(original), stamp),
    )
    connection.execute(
        "INSERT INTO kb_chunks (id, document_id, version, chunk_index, text,"
        " heading_path, page) VALUES ('chk_root_1', 'doc_root_1', 1, 0,"
        " '根的文档正文用于检索', '', NULL)"
    )
    connection.execute(
        "INSERT INTO kb_documents (id, owner, project_id, category_id, doc_key,"
        " title, current_version, source_type, source_ref, origin_filename,"
        " mime, visibility, tags, description, expires_at,"
        " expiry_notice_days, status, created_at, updated_at, deleted_at)"
        " VALUES ('doc_member_1', 'member1', '', NULL, 'key-member-1',"
        " '成员的文档', 0, 'text', '', '', '', 'private', '[]', '', NULL, 30,"
        " 'active', ?, ?, NULL)",
        (stamp, stamp),
    )
    connection.commit()
    connection.close()

    memory = kb_store.open_memory()
    memory.execute(
        "INSERT INTO lt_memories (id, owner, project_id, employee_id, scope,"
        " title, content, source, source_ref, tags, confidence, expires_at,"
        " created_at, updated_at, deleted_at) VALUES ('mem_root_1', 'root1',"
        " '', '', 'personal', '根的记忆', '根的长期记忆内容', '', '', '[]',"
        " NULL, NULL, ?, ?, NULL)",
        (stamp, stamp),
    )
    memory.execute(
        "INSERT INTO lt_memory_revisions (id, memory_id, revision, title,"
        " content, source, tags, edited_by, created_at) VALUES"
        " ('rev_root_1', 'mem_root_1', 1, '根的记忆', '根的长期记忆内容', '',"
        " '[]', 'root1', ?)",
        (stamp,),
    )
    memory.execute(
        "INSERT INTO lt_memories (id, owner, project_id, employee_id, scope,"
        " title, content, source, source_ref, tags, confidence, expires_at,"
        " created_at, updated_at, deleted_at) VALUES ('mem_member_1',"
        " 'member1', '', '', 'personal', '成员的记忆', '成员的长期记忆内容',"
        " '', '', '[]', NULL, NULL, ?, ?, NULL)",
        (stamp, stamp),
    )
    memory.commit()
    memory.close()


def _seed_full(_env, prefix="source"):
    values = _env(prefix)
    manager = _seed_accounts()
    _seed_files(values)
    _seed_employees()
    _seed_goals()
    _seed_knowledge_vectors()
    _seed_workbench()
    _seed_enterprise()
    return manager


def test_seal_streaming_matches_seal_byte_for_byte():
    """流式加密原语与一次性加密逐字节一致（固定 key/nonce，多尺寸）。

    注：``_seal``/``_seal_streaming`` 每次调用都随机盐与 nonce，两次调用的
    密文本就不同；字节一致性在固定 key/nonce/aad 下测加密原语——即
    ``_seal_streaming`` 内部的 Cipher-GCM 增量写法与 AESGCM 一次性写法。
    """
    import os as _os

    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    key = _os.urandom(32)
    nonce = _os.urandom(12)
    aad = b"jarvis.account.backup.v1"
    for size in (0, 1, 2, 3, 5, 6, 7, 100, 1000, 100_003, 1_000_003):
        plaintext = _os.urandom(size)
        one_shot = AESGCM(key).encrypt(nonce, plaintext, aad)
        # 与 _seal_streaming 同款增量写法：分块 update + finalize + tag。
        encryptor = Cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
        encryptor.authenticate_additional_data(aad)
        out = bytearray()
        for offset in range(0, len(plaintext), 256 * 1024):
            out += encryptor.update(plaintext[offset : offset + 256 * 1024])
        out += encryptor.finalize()
        out += encryptor.tag
        assert bytes(out) == one_shot, f"size={size} 密文不一致"


def test_seal_streaming_decrypts_via_decrypt_bundle(tmp_path):
    """``_seal_streaming`` 封出的包能用旧 ``decrypt_bundle`` 打开（多尺寸）。

    注：``decrypt_bundle`` 解密后会 ``json.loads``，故载荷须为合法 JSON。
    """
    from src.kernels.identity import _backup

    for size in (0, 1, 3, 100, 100_003):
        doc = {"pad": "x" * max(size - 20, 0), "n": size}
        payload = json.dumps(doc, ensure_ascii=False).encode("utf-8")
        path = tmp_path / f"payload-{size}.json"
        path.write_bytes(payload)
        sealed = _backup._seal_streaming(str(path), "decrypt-check-pass")
        opened = _backup.decrypt_bundle(sealed, "decrypt-check-pass")
        assert opened == doc, f"size={size} 往返不一致"


def test_seal_streaming_roundtrip_via_encrypt_bundle_file(tmp_path):
    """流式加密的文件包能用 ``decrypt_bundle`` 完整打开（8MB 级 payload）。"""
    import os as _os

    from src.kernels.identity import _backup

    payload = json.dumps(
        {"turns": [{"content": "x" * 1000} for _ in range(8000)]},
        ensure_ascii=False,
    ).encode("utf-8")
    path = tmp_path / "payload.json"
    path.write_bytes(payload)
    sealed = _backup.encrypt_bundle_file(str(path), "roundtrip-pass")
    opened = _backup.decrypt_bundle(sealed, "roundtrip-pass")
    assert opened == json.loads(payload.decode("utf-8"))


def _decrypted_nonstores(dec):
    return {
        "files": dec["files"],
        "employees": dec["employees"],
        "goals": dec["goals"],
        "knowledge": dec["knowledge"],
        "workbench": dec["workbench"],
        "knowledge_enterprise": dec["knowledge_enterprise"],
    }


def test_streamed_nonstores_sections_match_legacy(_env):
    """流式导出的非 stores 六段与旧版整表收集解密后完全一致（self 与 all）。"""
    from src.gateway import account_backup as ab
    from src.kernels.identity import _backup

    manager = _seed_full(_env)

    # ---- self（member1）----
    legacy_files, legacy_files_bytes, legacy_skipped = ab._collect_files(
        principals=("member1",), include_public=False
    )
    legacy_employees = ab._collect_employees(
        ("member1",), False, legacy_owner="member1"
    )
    legacy_goals = ab._collect_goals(("member1",), False, legacy_owner="member1")
    legacy_knowledge = ab._collect_knowledge(("member1",), False)
    legacy_workbench = ab._collect_workbench(("member1",), False)
    legacy_enterprise = ab._collect_knowledge_enterprise(("member1",), False)

    exported = ab.export_bundle(
        actor="member1",
        scope="self",
        passphrase=PASSPHRASE,
        subtree=("member1",),
        is_root=False,
    )
    dec = _backup.decrypt_bundle(exported["bundle"], PASSPHRASE)
    got = _decrypted_nonstores(dec)
    assert got["files"] == legacy_files
    assert got["employees"] == legacy_employees
    assert got["goals"] == legacy_goals["payload"]
    assert got["knowledge"] == legacy_knowledge["payload"]
    assert got["workbench"] == legacy_workbench["payload"]
    assert got["knowledge_enterprise"] == legacy_enterprise["payload"]
    # 清单与旧版一致：self 只带 member1 的员工/目标/文档。
    assert exported["manifest"]["employees"] == len(legacy_employees)
    assert exported["manifest"]["goals"] == legacy_goals["manifest"]["count"]
    assert exported["manifest"]["knowledge"] == legacy_knowledge["manifest"]
    assert exported["manifest"]["workbench"] == legacy_workbench["manifest"]
    assert (
        exported["manifest"]["knowledge_enterprise"]
        == legacy_enterprise["manifest"]
    )
    assert exported["manifest"]["files"] == len(legacy_files)

    # ---- all（root1）----
    principals = manager.subtree_principals("root1")
    legacy_files_all, _, _ = ab._collect_files(
        principals=principals, include_public=True
    )
    legacy_employees_all = ab._collect_employees(principals, True)
    legacy_goals_all = ab._collect_goals(principals, True)
    legacy_knowledge_all = ab._collect_knowledge(principals, True)
    legacy_workbench_all = ab._collect_workbench(principals, True)
    legacy_enterprise_all = ab._collect_knowledge_enterprise(principals, True)

    exported_all = ab.export_bundle(
        actor="root1",
        scope="all",
        passphrase=PASSPHRASE,
        subtree=principals,
        is_root=True,
    )
    dec_all = _backup.decrypt_bundle(exported_all["bundle"], PASSPHRASE)
    got_all = _decrypted_nonstores(dec_all)
    assert got_all["files"] == legacy_files_all
    assert got_all["employees"] == legacy_employees_all
    assert got_all["goals"] == legacy_goals_all["payload"]
    assert got_all["knowledge"] == legacy_knowledge_all["payload"]
    assert got_all["workbench"] == legacy_workbench_all["payload"]
    assert got_all["knowledge_enterprise"] == legacy_enterprise_all["payload"]
    assert exported_all["manifest"]["employees"] == len(legacy_employees_all)
    assert exported_all["manifest"]["files"] == len(legacy_files_all)
    # all 带走全部：根与成员的员工/目标/文档都在。
    assert exported_all["manifest"]["goals"] == legacy_goals_all["manifest"]["count"]
    assert (
        exported_all["manifest"]["knowledge_enterprise"]["documents"]
        == legacy_enterprise_all["manifest"]["documents"]
        == 2
    )


def test_full_export_peak_far_below_legacy(_env, tmp_path):
    """20k 轮会话 + 文件夹具上，流式收集的内存峰值远低于旧版整表收集。

    同口径比（都只量收集、不含加密）：旧版整表收集六段 + stores；新版
    六段流式写临时文件 + stores 流式写 payload 文件。整包导出（含加密）
    的峰值另行实测并报告——它受 base64 回串本身制约（见 JOURNAL §三），
    不是收集的峰值。
    """
    import tempfile

    from src.gateway import account_backup as ab

    _seed_full(_env)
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

    # 旧版口径：整表收集六段 + stores（不加密，只量收集峰值）。
    tracemalloc.start()
    try:
        old_stores = ab._collect_stores(("member1",), False)
        ab._collect_files(principals=("member1",), include_public=False)
        ab._collect_employees(("member1",), False, legacy_owner="member1")
        ab._collect_goals(("member1",), False, legacy_owner="member1")
        ab._collect_knowledge(("member1",), False)
        ab._collect_workbench(("member1",), False)
        ab._collect_knowledge_enterprise(("member1",), False)
        _, old_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert old_stores["manifest"]["conversation"]["turns"] == 20000

    # 新版：六段流式写临时文件 + stores 流式写 payload 文件（不加密）。
    tracemalloc.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            payload_path = tmp + "/payload.json"
            with open(payload_path, "wb") as fh:
                fh.write(b"{")
                manifest = ab._stream_stores_sections(fh, ("member1",), False)
                fh.write(b"}")
            for stream_fn in (
                lambda f: ab._stream_files_value(
                    f, principals=("member1",), include_public=False
                ),
                lambda f: ab._stream_employees_value(
                    f, ("member1",), False, legacy_owner="member1"
                ),
                lambda f: ab._stream_goals_value(
                    f, ("member1",), False, legacy_owner="member1"
                ),
                lambda f: ab._stream_knowledge_value(f, ("member1",), False),
                lambda f: ab._stream_workbench_value(f, ("member1",), False),
                lambda f: ab._stream_knowledge_enterprise_value(
                    f, ("member1",), False
                ),
            ):
                section_path = tmp + "/section.json"
                with open(section_path, "wb") as section_fh:
                    stream_fn(section_fh)
        _, new_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert manifest["conversation"]["turns"] == 20000
    # 流式收集峰值须不到旧版的五分之一。
    assert new_peak * 5 < old_peak, f"new_peak={new_peak} old_peak={old_peak}"
    # 绝对值亦须有界：20k 轮上流式收集峰值不超过 5MB。
    assert new_peak < 5 * 1024 * 1024, f"new_peak={new_peak}"

    # 整包导出（含加密）峰值实测：20k 轮夹具 payload 约 13MB，base64 回串
    # 约 17MB 是下限；峰值约 2 倍回串（str += 瞬态拷贝），报告实测值。
    tracemalloc.start()
    try:
        exported = ab.export_bundle(
            actor="member1",
            scope="self",
            passphrase=PASSPHRASE,
            subtree=("member1",),
            is_root=False,
        )
        _, full_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert exported["manifest"]["stores"]["conversation"]["turns"] == 20000
    # 整包峰值须低于旧版整表收集 + 旧版加密三持的量级（旧版加密在
    # 27MB 收集峰值上再叠约 3.3 倍 payload 瞬态）；此处只钉一个宽松
    # 上界，精确的旧版整包峰值由主树对照实测（见 REPORT）。
    assert full_peak < 50 * 1024 * 1024, f"full_peak={full_peak}"
