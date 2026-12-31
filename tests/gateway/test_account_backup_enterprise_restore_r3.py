"""R3 B3-F2 回归：备份恢复必须重建企业知识文档本体。

B3 场景 4 实测：企业文档删除是软删除（kb_documents 行保留、status=
'deleted'，分块硬删）。旧 restore 只按主键 INSERT OR IGNORE 合并，
软删残行把包里的文档本体整篇挡下，分块却能插回——报告报 chunk
已恢复，文档在列表/详情/搜索里仍缺。本文件钉住新口径：

* 建文档 → 导出备份 → 软删除 → 合并恢复 → 列表/详情/搜索全部可见
  且内容一致；
* 同 id 现场活文档仍优先（不覆盖、不复活改写）；
* 重复 restore 幂等：不产生重复文档行。
"""

from __future__ import annotations

import pytest

PASSPHRASE = "backup-passphrase-123"
MARKER = "F2RESTOREMARKER"


@pytest.fixture()
def _env(monkeypatch, tmp_path):
    """单实例隔离路径（沿用 polish4 测试的搭法，只保留本用例要的面）。"""
    import src.ai.conversation_store as conversation_module
    import src.kernels.identity as identity_module

    base = tmp_path / "inst"
    base.mkdir(parents=True, exist_ok=True)
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "r3f2-integrity-key",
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
        "JARVIS_KNOWLEDGE_ENTERPRISE_DB": str(base / "knowledge_enterprise.sqlite3"),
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


def _seed_root():
    from src.kernels.identity import get_identity_manager

    manager = get_identity_manager()
    manager.register_root_account("root1", permissions={"*"})
    return manager


def _viewer():
    from src.ai.knowledge.service import Viewer

    return Viewer("root1", ("root1",), True)


def _ingest_doc():
    from src.ai.knowledge import service

    return service.ingest_text(
        _viewer(),
        text=f"企业知识恢复回归正文，唯一标记 {MARKER} 用于全文检索。",
        title="F2恢复文档",
        doc_key="f2-restore-doc",
        category_id="cat_enterprise",
        source_ref="手工录入",
    )


def _export():
    from src.gateway.account_backup import export_bundle

    return export_bundle(
        actor="root1",
        scope="all",
        passphrase=PASSPHRASE,
        subtree=["root1"],
        is_root=True,
    )


def test_merge_restore_rebuilds_soft_deleted_enterprise_document(_env):
    from src.ai.knowledge import service
    from src.gateway.account_backup import import_bundle_for_account

    _seed_root()
    created = _ingest_doc()
    doc_id = created["id"]
    exported = _export()
    assert exported["manifest"]["knowledge_enterprise"]["documents"] == 1

    # 破坏：走产品软删除（行保留 status='deleted'、分块硬删）。
    service.delete_document(_viewer(), doc_id)
    assert service.list_documents(_viewer())["total"] == 0
    assert service.search(_viewer(), MARKER)["count"] == 0
    with pytest.raises(Exception):
        service.get_document(_viewer(), doc_id)

    result = import_bundle_for_account(
        bundle=exported["bundle"], passphrase=PASSPHRASE, actor="root1"
    )
    assert result["knowledge_enterprise"]["documents"] == 1
    assert result["knowledge_enterprise"]["chunks"] >= 1

    listing = service.list_documents(_viewer())
    assert listing["total"] == 1
    assert listing["documents"][0]["id"] == doc_id
    assert listing["documents"][0]["title"] == "F2恢复文档"

    detail = service.get_document(_viewer(), doc_id)
    assert MARKER in detail["text"]

    found = service.search(_viewer(), MARKER)
    assert found["count"] >= 1
    assert found["hits"][0]["document_id"] == doc_id


def test_restore_enterprise_is_idempotent_after_resurrection(_env):
    from src.ai.knowledge import store as kb_store
    from src.gateway.account_backup import (
        _collect_knowledge_enterprise,
        _restore_knowledge_enterprise,
    )

    _seed_root()
    created = _ingest_doc()
    doc_id = created["id"]
    payload = _collect_knowledge_enterprise(["root1"], False)["payload"]

    from src.ai.knowledge import service

    service.delete_document(_viewer(), doc_id)

    first = _restore_knowledge_enterprise(payload)
    assert first["documents"] == 1
    second = _restore_knowledge_enterprise(payload)
    assert second["documents"] == 0
    assert second["documents_skipped"] == 1

    connection = kb_store.open_knowledge()
    try:
        rows = connection.execute(
            "SELECT status, deleted_at FROM kb_documents WHERE id = ?", (doc_id,)
        ).fetchall()
    finally:
        connection.close()
    assert len(rows) == 1
    assert rows[0][0] == "active"
    assert rows[0][1] is None
    assert service.list_documents(_viewer())["total"] == 1


def test_restore_does_not_overwrite_live_local_document(_env):
    from src.ai.knowledge import service
    from src.gateway.account_backup import (
        _collect_knowledge_enterprise,
        _restore_knowledge_enterprise,
    )

    _seed_root()
    created = _ingest_doc()
    payload = _collect_knowledge_enterprise(["root1"], False)["payload"]
    # 篡改包里的标题：现场活文档优先，restore 不得覆盖。
    payload["documents"][0]["title"] = "包里的标题不应覆盖现场"

    report = _restore_knowledge_enterprise(payload)
    assert report["documents"] == 0
    assert report["documents_skipped"] == 1
    detail = service.get_document(_viewer(), created["id"])
    assert detail["title"] == "F2恢复文档"
