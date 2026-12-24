"""JARVIS 核心数据迁移包 manifest 真实性（V1.0 封版 A 线）。

Hughes 2026-12-11 裁定：统一称 JARVIS 核心数据迁移包 / Core Data
Migration Package；manifest 六要素（包含/排除类别、排除原因、数据归属、
授权范围、版本兼容性）；13 类 store 整类 + 表级漏项为 V1.0 有记录例外
并向用户披露；旧包缺字段不崩、不升权；产品面禁过宣称。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

PASSPHRASE = "core-migration-pass-123"
ROOT = Path(__file__).resolve().parents[2]
SIX = ("included_categories", "excluded_categories", "exclusion_reasons",
       "data_ownership", "authorization_scope", "version_compatibility")
WHOLE_13 = ["task_ledger", "workflows", "audit_chain", "usage_ledger",
            "skills_and_bindings", "correction_rules", "organizations",
            "projects", "calendar", "channels", "approvals", "budgets",
            "key_limits"]
TABLE_8 = ["account_memory_quarantine", "account_memory_decisions",
           "conversation_meta", "conversation_summaries", "session_titles",
           "shared_threads", "shared_thread_messages", "profile_pending_facts"]


def test_manifest_six_elements_roundtrip():
    from src.gateway.account_backup import _core_manifest_fields

    fields = _core_manifest_fields(scope="all", actor="root1",
                                   members=["member1", "root1"], skipped_count=2)
    restored = json.loads(json.dumps(fields, ensure_ascii=False))
    for key in SIX:
        assert restored[key], key
    assert restored["package_name_zh"] == "JARVIS 核心数据迁移包"
    assert restored["package_name_en"] == "Core Data Migration Package"
    excluded_ids = [r["id"] for r in restored["excluded_categories"]]
    for cid in WHOLE_13 + TABLE_8 + ["model_keys", "login_tokens"]:
        assert cid in excluded_ids, cid
    # 排除类别与排除原因逐项对齐，每项双语原因非空
    reasons = {r["id"]: r for r in restored["exclusion_reasons"]}
    assert set(reasons) == set(excluded_ids)
    for row in restored["excluded_categories"]:
        assert row["category_zh"] and row["category_en"]
        assert reasons[row["id"]]["reason_zh"] and reasons[row["id"]]["reason_en"]
    assert restored["data_ownership"]["owners"] == ["member1", "root1"]
    assert restored["authorization_scope"]["scope"] == "all"
    assert restored["authorization_scope"]["skipped_files"] == 2
    assert restored["version_compatibility"]["envelope_format"] == "jarvis.account.bundle.v1"
    exc = restored["known_exceptions"]
    assert exc["whole_store_categories_excluded"] == WHOLE_13
    assert exc["table_level_omissions"] == TABLE_8
    assert exc["ownership_filter_audit"] == "scheduled_before_v2"
    # self 口径归属只本人
    own = _core_manifest_fields(scope="self", actor="member1", members=["member1"])
    assert own["data_ownership"]["owners"] == ["member1"]
    assert "仅导出人本人" in own["data_ownership"]["ownership_zh"]


def test_disclosure_user_visible_bilingual():
    from src.gateway.account_backup import (
        core_package_disclosure_en, core_package_disclosure_zh)

    zh, en = core_package_disclosure_zh(), core_package_disclosure_en()
    assert "JARVIS 核心数据迁移包" in zh and "Core Data Migration Package" in zh
    assert "Core Data Migration Package" in en
    for name in ("任务台账", "审计链", "Key 限额", "account_memory_decisions",
                 "profile_pending_facts", "V1.0 有记录例外", "V2.0"):
        assert name in zh, name
    for name in ("Task ledger", "Audit chain", "Key limits", "V1.0", "V2.0"):
        assert name in en, name
    # ci-cj: 旧 Backup.tsx 披露面已随 console 整删；ui2 等价面
    # 是迁移包导出通道（backupExportBundle -> /v1/accounts/
    # backup/export，口令必填）。清单披露本体仍由上方后端
    # disclosure 双语断言钉住；ui2 未逐项展示 EXPORT_SCOPE
    # 清单，登记为界面缺口，不冒充已展示。
    host = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "function backupExportBundle(passphrase, scope)" in host
    assert '"/v1/accounts/backup/export"' in host
    assert "导出迁移包" in host and "迁移包口令" in host


@pytest.mark.parametrize("legacy", [None, {}, "junk", 42, {"members": ["a"]},
                                    {"included_categories": []}])
def test_legacy_manifest_missing_fields_no_crash_no_elevation(legacy):
    from src.gateway.account_backup import _manifest_with_disclosure

    out = _manifest_with_disclosure(legacy)
    for key in SIX:
        assert out[key], key
    assert out["legacy_manifest"] is True
    # 不升权：授权范围如实标 legacy_unknown，绝不默认 all
    assert out["authorization_scope"]["scope"] == "legacy_unknown"
    assert "不授予任何额外权限" in out["legacy_manifest_note_zh"]


def test_new_manifest_preserved_verbatim():
    from src.gateway.account_backup import (
        _core_manifest_fields, _manifest_with_disclosure)

    fields = _core_manifest_fields(scope="self", actor="m", members=["m"])
    out = _manifest_with_disclosure(dict(fields))
    assert out == fields and "legacy_manifest" not in out


def test_forbidden_claims_zero_on_product_surfaces():
    # 禁词以拼接构造，避免本测试文件自身成为命中源
    forbidden = ["完整" + "备份", "完整无损" + "迁移", "一键完整" + "导出",
                 "全量数据" + "恢复", "无损" + "迁移", "完整" + "迁移",
                 "导出全部" + "数据", "一键导出" + "全部",
                 "full " + "backup", "complete " + "backup",
                 "lossless " + "migration", "one-click full " + "export",
                 "full data " + "recovery", "complete data " + "recovery"]
    surfaces = [
        "src/gateway/account_backup.py", "src/gateway/cloud_backup.py",
        "src/gateway/data_portability.py",
        # ci-cj: 旧 console 披露面已删，禁词面改指 ui2 唯一界面
        # 作者源+宿主（等价产品面，禁词零命中口径不变）。
        "ui2-clean/index.html",
        "frontend/src/workbench/settings-island.tsx",
        "docs/account-hierarchy.md", "docs/UPGRADE-MIGRATION-ROLLBACK.md",
        "docs/compliance/data-ownership-statement.md",
    ]
    hits = []
    for rel in surfaces:
        text = (ROOT / rel).read_text(encoding="utf-8", errors="ignore").lower()
        for term in forbidden:
            if term.lower() in text:
                hits.append((rel, term))
    assert hits == []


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
        }
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        monkeypatch.setattr(identity_module, "_global_manager", None)
        monkeypatch.setattr(
            conversation_module, "_conversation_store",
            conversation_module.ConversationStore(values["CONVERSATION_DB_PATH"]))
        return values

    return apply


def test_export_import_roundtrip_manifest_and_notice(_env):
    from src.gateway.account_backup import export_bundle, import_bundle
    from src.kernels.identity import get_identity_manager

    _env("source")
    manager = get_identity_manager()
    manager.register_root_account("root1", permissions={"*"})
    exported = export_bundle(actor="root1", scope="all", passphrase=PASSPHRASE,
                             subtree=manager.subtree_principals("root1"),
                             is_root=True)
    manifest = exported["manifest"]
    for key in SIX:
        assert manifest[key], key
    assert manifest["package_name_en"] == "Core Data Migration Package"
    assert "JARVIS 核心数据迁移包" in exported["notice"]
    assert "任务台账" in exported["notice"] and "V2.0" in exported["notice"]

    _env("target")
    imported = import_bundle(bundle=exported["bundle"], passphrase=PASSPHRASE)
    assert imported["ok"] is True
    for key in SIX:
        assert imported["manifest"][key], key
    assert imported["manifest"]["known_exceptions"]["whole_store_categories_excluded"] == WHOLE_13
    assert "JARVIS 核心数据迁移包" in imported["notice"]
