"""V1.0 封版必修：bots 四列迁移静默提权修复（架构建议 §1）。

正向：新包四列（shape/system_prompt/tools/probation）完整往返一致，
probation 态不升、tools 名单不放宽。
负向：旧包缺四键导入后 Bot 落地且权限不放大（probation=试用期、
tools=[] 显式无工具），报告 bots_legacy_defaults 如实计数。
跨账号负例：成员导出只带自己的 Bot，不带根的 Bot 四列数据。
"""

from __future__ import annotations

import json
import sqlite3

import pytest

PASSPHRASE = "backup-passphrase-123"
PROBATION_JSON = json.dumps(
    {
        "state": "probation",
        "origin": "created",
        "approved_streak": 2,
        "total_approved": 2,
        "total_rejected": 0,
        "pending": {},
        "history": [{"event": "entered_probation", "at": 1.0, "origin": "created"}],
        "created_at": 1.0,
        "updated_at": 1.0,
    },
    ensure_ascii=False,
)
TOOLS_JSON = json.dumps(["read_file", "search"])


@pytest.fixture()
def _env(monkeypatch, tmp_path):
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


def _seed():
    from src.kernels.identity import get_identity_manager
    from src.workbench.store import WorkbenchStore

    manager = get_identity_manager()
    manager.register_root_account("root1", permissions={"*"})
    manager.register_self_service_account("member1")
    store = WorkbenchStore()
    bot = store.create_bot("root1", {"name": "试用Bot", "job": "管账"})
    member_bot = store.create_bot("member1", {"name": "成员Bot"})
    conn = sqlite3.connect(store._db_path)
    conn.execute(
        "UPDATE bots SET shape=?, system_prompt=?, tools=?, probation=? "
        "WHERE id=?",
        ("orb", "你只管账，不闲聊。", TOOLS_JSON, PROBATION_JSON, bot["id"]),
    )
    conn.commit()
    conn.close()
    return bot["id"], member_bot["id"]


def _bot_row(bot_id: str) -> dict:
    from src.workbench.store import WorkbenchStore

    store = WorkbenchStore()
    conn = sqlite3.connect(store._db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM bots WHERE id=?", (bot_id,)).fetchone()
    conn.close()
    return dict(row) if row else {}


def test_new_bundle_roundtrips_four_columns(_env):
    from src.gateway.account_backup import export_bundle, import_bundle

    _env("source")
    bot_id, _member_id = _seed()
    exported = export_bundle(
        actor="root1", scope="all", passphrase=PASSPHRASE,
        subtree=["root1", "member1"], is_root=True,
    )
    _env("target")
    result = import_bundle(bundle=exported["bundle"], passphrase=PASSPHRASE)
    assert result["workbench"]["bots"] == 2
    assert result["workbench"]["bots_legacy_defaults"] == 0
    row = _bot_row(bot_id)
    assert row["shape"] == "orb"
    assert row["system_prompt"] == "你只管账，不闲聊。"
    assert row["tools"] == TOOLS_JSON
    assert row["probation"] == PROBATION_JSON
    # probation 态不升、tools 名单不放宽
    assert json.loads(row["probation"])["state"] == "probation"
    assert json.loads(row["tools"]) == ["read_file", "search"]


def test_legacy_bundle_missing_columns_gets_conservative_defaults(_env):
    from src.gateway.account_backup import _restore_workbench

    _env("target")
    legacy_row = {
        "id": "legacy-bot-1", "owner": "root1", "name": "旧包Bot",
        "job": "", "personality": "", "idea": "", "direction": "",
        "mood": "", "gender": "", "color": "", "accessory": "",
        "model_id": "", "pinned": 0, "hidden": 0, "group_id": "",
        "routines": "[]", "order_index": 0, "avatar_url": "",
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-01-01T00:00:00Z",
        # shape/system_prompt/tools/probation 四键缺失（旧包格式）
    }
    report = _restore_workbench({"bots": [legacy_row]})
    assert report["bots"] == 1
    assert report["bots_legacy_defaults"] == 1
    row = _bot_row("legacy-bot-1")
    assert row, "旧包 Bot 不得被整行跳过"
    assert row["shape"] == ""
    assert row["system_prompt"] == ""
    # 权限不放大：tools 显式无工具（非 NULL 不限制）、probation 试用期
    assert row["tools"] == "[]"
    probation = json.loads(row["probation"])
    assert probation["state"] == "probation"
    assert probation["origin"] == "bundle_legacy_restore"


def test_member_export_does_not_carry_root_bot(_env):
    from src.gateway.account_backup import export_bundle, import_bundle_for_account

    _env("source")
    bot_id, member_id = _seed()
    exported = export_bundle(
        actor="member1", scope="self", passphrase=PASSPHRASE,
        subtree=["member1"], is_root=False,
    )
    _env("target")
    from src.kernels.identity import get_identity_manager
    manager = get_identity_manager()
    manager.register_root_account("root1", permissions={"*"})
    manager.register_self_service_account("member1")
    result = import_bundle_for_account(
        bundle=exported["bundle"], passphrase=PASSPHRASE, actor="member1",
    )
    assert _bot_row(bot_id) == {}, "成员包不得带根的 Bot"
    assert _bot_row(member_id), "成员自己的 Bot 应落地"
