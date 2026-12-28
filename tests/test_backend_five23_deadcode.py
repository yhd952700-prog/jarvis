"""backend-five23 分片 B：近重复语义面继续收敛等价与负测。

AST 归一化全扫（12744 个 >=6 行函数、精确重复 81 组/常量抽象
191 组，五22 时 179 组）逐组核对后收敛，公开名全保留：

1. descriptive_stats/forecast 数值事实编码（_element_fact 仅
   repr 字段差、_values_facts 逐字）收 descriptive_stats 单权威。
2. pipelines builder 分支/主线 stage 添加器、PipelineHooks
   on_* 流式注册收单判定。
3. gateway/models 本机 Ollama 判定删副本、委托 ai.net_guard；
   upgrade compat/keyformat _target_is_legacy 收 common.semver；
   account_memory/recovery_handoff _parse_time 收 iso_time
   parse_iso_utc_or_none；SQLite magic/is_sqlite_file 四处收
   common.sqlite_store。
4. data_retention 企业知识/工作流 prune 收父子表通用判定；
   account_settings 两 setter、model_hub list/delete/update/
   global_pk、intel latest_*、task_drafts confirm/dismiss、
   account_erasure 两表擦除各收单权威。
5. env_hour（patrol/brief/summary 三口径同义）、env_failfast_int
   （local_scheduler 两处+system_jobs）、每日作业 register/seed
   三处、system_jobs next UTC 两处与 _audit（=workers audit）、
   local_handlers 每日 seed 三处收单权威。
6. cli shell 未实现命令三处、desktop 窗口 load_page/目录默认/
   firewall 查询、avatar resolved 类通知、distill 两 store
   初始化、org/projects 名称/说明校验、integrations 小包装
   （airtable 公式/asana tag/brevo 名单/gitlab pipeline/
   notion 实体输出）、json loads_or 别名两处收单权威。

刻意分离：dual_engine 20 模块 build_request/default_client
包装（公开名绑定面）、Space/账号/审批判定面（_caller_scope/
_owners_for/_validated_space_id/_can_decide/approvals 与 plans
approve/reject、connections drafts、selfmod confirm_*，分片 A/
历批登记）、kernels mark_action_denied/failed（两信号语义）、
monday archive_*（GraphQL 字面）、channels/email_rules 路径
包装（绑定面）、pipelines/model_gateway 抽象契约方法（接口
面非重复实现）、calendar/ledger account_ids 删除（账号面）、
routines ensure digest 与 local_handlers seed interval 包装
（已收本体、包装是绑定面）、mlops get_lineage 一行委托不造
新权威、knowledge may_write/may_delete 与 reserved_boundary
（权限判定面）。
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# ---------------------------------------------------------- numeric facts
def test_numeric_facts_single_authority():
    from src.common import descriptive_stats as ds
    from src.common import forecast as fc
    from src.common.series_value import series_element_fact

    # repr 字段差保留：描述统计带 repr、预测不带（ci28:
    # 本体已迁 series_value，forecast 委托 forecast_value）
    assert ds._element_fact(3) == {"t": "number", "v": 3, "repr": "3"}
    assert series_element_fact(3, include_repr=False) == {
        "t": "number", "v": 3}
    assert ds._element_fact(True) == {"t": "bool"}
    assert series_element_fact("x", include_repr=False) == {"t": "str"}
    # nonfinite 两边都带 repr（核心拒绝文案）
    assert series_element_fact(
        float("inf"), include_repr=False) == {
        "t": "nonfinite", "repr": "inf"}
    assert ds._element_fact(float("nan"))["t"] == "nonfinite"
    assert ds._values_facts(None) == {"values_kind": "none"}
    assert fc._values_facts([1, "a"])["values"][1] == {"t": "str"}
    assert ds._values_facts(5) is None
    # 本体只在 series_value 一处，descriptive/forecast 只委托
    assert "def series_element_fact" in _src("src/common/series_value.py")
    assert "series_element_fact" in _src(
        "src/common/descriptive_stats.py")
    assert "def _element_fact" not in _src("src/common/forecast.py")
    assert "forecast_values_facts_or_none" in _src(
        "src/common/forecast.py")


# ---------------------------------------------------------- pipelines
def test_pipeline_builder_stage_adders_single_authority():
    src = _src("src/pipelines/builder.py")
    assert src.count("def _add_stage") == 2  # 分支 + 主线各一判定
    assert src.count("return self._add_stage(") == 9  # 分支4+主线5


def test_pipeline_hooks_fluent_single_authority():
    from src.pipelines.base import PipelineHooks

    hooks = PipelineHooks()
    seen = []
    assert hooks.on_start(lambda ctx: seen.append("s")) is hooks
    assert hooks.on_error(lambda e, c: seen.append("e")) is hooks
    hooks.fire("on_start", None)
    assert seen == ["s"]
    assert _src("src/pipelines/base.py").count("self.register(") == 1


# ---------------------------------------------------------- ollama / legacy / time / sqlite
def test_local_ollama_single_authority(monkeypatch):
    from src.ai import net_guard
    from src.gateway import models

    assert models._local_ollama_urls is net_guard.local_ollama_urls
    assert models._is_local_ollama is net_guard.is_local_ollama
    monkeypatch.setenv("OLLAMA_BASE_URL", "127.0.0.1:9999/")
    assert net_guard.is_local_ollama("http://127.0.0.1:9999/v1")
    assert not net_guard.is_local_ollama("http://127.0.0.1:2375")


def test_target_is_legacy_single_authority():
    from src.common.semver import target_is_legacy
    from src.upgrade import compat, keyformat

    assert target_is_legacy(None, "0.1.2") is True
    assert target_is_legacy("0.1.1", "0.1.2") is True
    assert target_is_legacy("0.1.2", "0.1.2") is False
    assert target_is_legacy("not-a-version", "0.1.2") is True
    assert compat._target_is_legacy("0.0.1") is True
    assert keyformat._target_is_legacy("9.9.9") is False
    assert "Version(str(target_version))" not in _src("src/upgrade/compat.py")
    assert "Version(str(target_version))" not in _src("src/upgrade/keyformat.py")


def test_parse_time_single_authority():
    from src.common.iso_time import parse_iso_utc_or_none
    from src.gateway import account_memory, recovery_handoff

    assert account_memory._parse_time is parse_iso_utc_or_none
    assert recovery_handoff._parse_time is parse_iso_utc_or_none
    assert parse_iso_utc_or_none("") is None
    assert parse_iso_utc_or_none("junk") is None
    naive = parse_iso_utc_or_none("2026-12-19T10:00:00")
    assert naive.tzinfo is timezone.utc
    aware = parse_iso_utc_or_none("2026-12-19T10:00:00+08:00")
    assert aware.utcoffset().total_seconds() == 8 * 3600


def test_sqlite_magic_single_authority(tmp_path):
    from src.backup import backup_manager
    from src.common.sqlite_store import SQLITE_MAGIC, is_sqlite_file
    from src.desktop import diagnostics, repair
    from src.upgrade import dataguard

    assert backup_manager._SQLITE_MAGIC is SQLITE_MAGIC
    assert dataguard._SQLITE_MAGIC is SQLITE_MAGIC
    assert diagnostics._SQLITE_MAGIC is SQLITE_MAGIC
    assert repair._SQLITE_MAGIC is SQLITE_MAGIC
    assert backup_manager._is_sqlite_file is is_sqlite_file
    assert dataguard.is_sqlite_file is is_sqlite_file
    db = tmp_path / "x.db"
    db.write_bytes(SQLITE_MAGIC + b"rest")
    assert is_sqlite_file(db) is True
    db.write_bytes(b"nope")
    assert is_sqlite_file(db) is False
    assert is_sqlite_file(tmp_path / "missing") is False


# ---------------------------------------------------------- data_retention prune
def test_prune_parent_child_single_authority(tmp_path):
    import sqlite3

    from src.data_retention import prune_knowledge_enterprise, prune_workflows

    assert prune_knowledge_enterprise(tmp_path / "no.db", "2026-01-01") == {
        "skipped": True, "documents": 0, "versions": 0, "chunks": 0}
    db = tmp_path / "kb.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE kb_documents(id TEXT, status TEXT, deleted_at TEXT);"
        "CREATE TABLE kb_document_versions(document_id TEXT);"
        "CREATE TABLE kb_chunks(document_id TEXT);"
        "INSERT INTO kb_documents VALUES('a','deleted','2025-01-01'),"
        "('b','active','2025-01-01'),('c','deleted','2027-01-01');"
        "INSERT INTO kb_document_versions VALUES('a'),('b');"
        "INSERT INTO kb_chunks VALUES('a'),('a'),('c');")
    conn.commit(); conn.close()
    out = prune_knowledge_enterprise(db, "2026-01-01")
    assert out == {"skipped": False, "documents": 1, "versions": 1, "chunks": 2}

    wf = tmp_path / "wf.db"
    conn = sqlite3.connect(wf)
    conn.executescript(
        "CREATE TABLE workflow_runs(run_id TEXT, created_at REAL);"
        "CREATE TABLE workflow_steps(run_id TEXT);"
        "INSERT INTO workflow_runs VALUES('r1',1),('r2',999);"
        "INSERT INTO workflow_steps VALUES('r1'),('r2');")
    conn.commit(); conn.close()
    # workflow_approvals 表不存在时跳过该子表（既有口径）
    out = prune_workflows(wf, 100.0)
    assert out == {"skipped": False, "runs": 1, "steps": 1, "approvals": 0}
    assert _src("src/data_retention.py").count("def _prune_parent_child") == 1


# ---------------------------------------------------------- account_settings / model_hub / intel
def test_account_settings_setter_single_authority(tmp_path, monkeypatch):
    from src.gateway import account_settings as st

    monkeypatch.setenv(st.SETTINGS_FILE_ENV, str(tmp_path / "s.json"))
    assert st.set_allow_self_registration(False)["allow_self_registration"] is False
    out = st.set_idle_lock_timeout_seconds(120)
    assert out["idle_lock_timeout_seconds"] == 120
    assert out["allow_self_registration"] is False  # 不互相覆盖
    assert _src("src/gateway/account_settings.py").count("exclusive_file_lock(") == 1


def test_model_hub_crud_single_authority(tmp_path):
    from src.model_hub.store import ModelHubStore

    store = ModelHubStore(str(tmp_path / "hub.db"))
    try:
        store.insert_provider({"provider_id": "p1", "adapter_type": "openai",
                               "protocol": "openai", "auth_kind": "api_key",
                               "display_name": "P", "created_at": "t",
                               "updated_at": "t"})
        store.insert_account({"account_id": "a1", "provider_id": "p1",
                              "label": "A", "credential_ref": "r",
                              "created_at": "t", "updated_at": "t"})
        store.insert_model({"model_pk": "m1", "provider_id": "p1",
                            "upstream_model_id": "u", "display_name": "M",
                            "created_at": "t", "updated_at": "t"})
        assert [r["provider_id"] for r in store.list_providers()] == ["p1"]
        assert [r["account_id"] for r in store.list_accounts("p1")] == ["a1"]
        assert store.list_accounts("nope") == []
        assert [r["model_pk"] for r in store.list_models()] == ["m1"]
        assert store.list_bindings() == []
        upd = store.update_model("m1", {"enabled": False, "bogus": 1})
        assert upd["enabled"] in (0, False)
        upd = store.update_account("a1", {"credential_present": True})
        assert upd["credential_present"] in (1, True)
        store.set_global_default_pk("m1", fallback_model_pk="m1")
        assert store.get_global_default_pk() == "m1"
        assert store.get_global_fallback_pk() == "m1"
        assert store.delete_model("m1") is True
        assert store.delete_model("m1") is False
        assert store.delete_account("a1") is True
        assert store.delete_provider("p1") is True
    finally:
        store.close()
    src = _src("src/model_hub/store.py")
    assert src.count("def _list_rows") == 1
    assert src.count("def _update_row") == 1
    assert src.count("def _delete_row") == 1


def test_intel_latest_single_authority(tmp_path):
    from src.intel.store import IntelStore

    store = IntelStore(str(tmp_path / "intel.db"))
    try:
        assert store.latest_snapshot("r") is None
        assert store.latest_change("r") is None
        assert store.latest_comparable_snapshot("r") is None
    finally:
        store.close()
    assert _src("src/intel/store.py").count("def _latest_by_repo") == 1


# ---------------------------------------------------------- env hour / failfast
def test_env_hour_single_authority(monkeypatch):
    from src.common.env_parse import env_hour
    from src.tasks import content_patrol, daily_summary, morning_brief

    monkeypatch.setenv("X_HOUR", "7")
    assert env_hour("X_HOUR", 3) == 7
    monkeypatch.setenv("X_HOUR", "24")
    assert env_hour("X_HOUR", 3) == 3  # 越界回默认不 clamp
    monkeypatch.setenv("X_HOUR", "junk")
    assert env_hour("X_HOUR", 3) == 3
    monkeypatch.delenv("X_HOUR")
    assert env_hour("X_HOUR", 3) == 3
    monkeypatch.setenv(content_patrol.PATROL_HOUR_ENV, "5")
    assert content_patrol.patrol_hour() == 5
    monkeypatch.setenv(morning_brief.BRIEF_HOUR_ENV, "6")
    assert morning_brief.brief_hour() == 6
    monkeypatch.setenv(daily_summary.HOUR_ENV, "8")
    assert daily_summary.summary_hour() == 8


def test_env_failfast_int_single_authority(monkeypatch):
    from src.common.env_parse import env_failfast_int
    from src.tasks import local_scheduler, system_jobs

    monkeypatch.delenv("X_INT", raising=False)
    assert env_failfast_int("X_INT", 4, 1) == 4
    monkeypatch.setenv("X_INT", "9")
    assert env_failfast_int("X_INT", 4, 1) == 9
    monkeypatch.setenv("X_INT", "junk")
    with pytest.raises(ValueError, match="must be an integer"):
        env_failfast_int("X_INT", 4, 1)
    monkeypatch.setenv("X_INT", "0")
    with pytest.raises(ValueError, match="must be >= 1"):
        env_failfast_int("X_INT", 4, 1)
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_CONCURRENCY", "2")
    assert local_scheduler.default_max_concurrency() == 2
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_MAX_QUEUE", "0")
    with pytest.raises(ValueError):
        local_scheduler.default_max_queue()
    monkeypatch.setenv("JARVIS_RECOVERY_SCAN_INTERVAL", "3")
    with pytest.raises(ValueError, match=">= 5s, got 3"):
        system_jobs.recovery_interval_seconds()


# ---------------------------------------------------------- daily jobs / system jobs
def test_daily_job_register_seed_single_authority():
    from src.tasks.reminder_time import register_daily_job, seed_daily_job

    class FakeScheduler:
        def __init__(self):
            self.handlers = {}
            self.enqueued = []

        def register(self, job, handler):
            self.handlers[job] = handler

        def registered_jobs(self):
            return list(self.handlers)

        def enqueue(self, job, run_at=None, job_key=None, payload=None):
            self.enqueued.append((job, run_at, job_key, payload))
            return 42

        def now(self):
            return datetime(2026, 12, 19, tzinfo=timezone.utc)

    sched = FakeScheduler()
    run_at = datetime(2026, 12, 20, tzinfo=timezone.utc)
    assert register_daily_job(sched, "job.x", lambda s, **p: None) == ["job.x"]
    assert seed_daily_job(sched, "job.x", lambda now: run_at,
                          lambda r: "k:1") == 42
    assert sched.enqueued[0][2] == "k:1"
    for rel in ("src/tasks/content_patrol.py", "src/tasks/morning_brief.py",
                "src/tasks/daily_summary.py"):
        assert "register_daily_job(" in _src(rel), rel
        assert "seed_daily_job(" in _src(rel), rel


def test_system_jobs_next_utc_and_audit_single_authority():
    from src.tasks import system_jobs
    from src.workers._support import audit

    assert system_jobs._audit is audit
    now = datetime(2026, 12, 19, 3, 30, tzinfo=timezone.utc)
    nxt = system_jobs.next_audit_reconciliation_run(now)
    assert (nxt.day, nxt.hour, nxt.minute) == (20, 3, 30)
    nxt = system_jobs.next_redteam_selfcheck_run(now)
    assert (nxt.day, nxt.hour, nxt.minute) == (19, 4, 10)
    assert _src("src/tasks/system_jobs.py").count("def _next_utc_run") == 1


def test_local_handlers_seed_daily_single_authority():
    src = _src("src/tasks/local_handlers.py")
    assert src.count("def _seed_daily(") == 1
    assert src.count("scheduler.enqueue(") == 1


# ---------------------------------------------------------- misc groups
def test_shell_unimplemented_single_authority():
    from src.cli.shell_commands import ShellSession

    session = ShellSession.__new__(ShellSession)
    assert session._cmd_agent([])["usage"].startswith("agent ")
    out = session._cmd_memory(["add"])
    assert out["status"] == "not_implemented"
    assert out["memory_command"] == "add"
    out = session._cmd_health(["check"])
    assert "health checker" in out["error"]
    assert _src("src/cli/shell_commands.py").count("def _cmd_unimplemented") == 1


def test_account_erasure_table_single_authority():
    src = _src("src/gateway/account_erasure.py")
    assert src.count("def _erase_owner_table") == 1
    assert src.count("SELECT COUNT(*) FROM account_memory_") == 0


def test_task_drafts_transition_single_authority(tmp_path):
    from src.integrations.task_drafts import TaskDraftStore

    store = TaskDraftStore(str(tmp_path / "drafts.db"))
    draft = store.create(source="s", title="t", account_id="owner1")
    assert store.confirm(draft["draft_id"], account_ids=["other"]) is None
    confirmed = store.confirm(draft["draft_id"], account_ids=["owner1"])
    assert confirmed["status"] == "confirmed"
    # 非 draft 状态原样返回（既有口径）
    assert store.dismiss(draft["draft_id"])["status"] == "confirmed"
    draft2 = store.create(source="s", title="t2", account_id="owner1")
    assert store.dismiss(draft2["draft_id"])["status"] == "dismissed"
    assert _src("src/integrations/task_drafts.py").count("def _transition") == 1


def test_desktop_helpers_single_authority(monkeypatch):
    from src.desktop import firewall, repair

    monkeypatch.setenv(repair.CONSOLE_DIST_ENV, "~/console-x")
    assert repair.console_dir_default() == Path("~/console-x").expanduser()
    monkeypatch.delenv(repair.UI2_DIR_ENV, raising=False)
    assert repair.ui2_dir_default().name == "ui2-workbench"
    assert _src("src/desktop/repair.py").count("def _env_dir_default") == 1
    assert _src("src/desktop/firewall.py").count("def _query_list(") == 1
    assert _src("src/desktop/native_window.py").count("def _load_page") == 1
    assert _src("src/desktop/native_window.py").count("load_html(") == 1
    assert callable(firewall._query_profiles)


def test_avatar_resolved_notify_single_authority():
    src = _src("src/avatar_state_adapters.py")
    assert src.count("def _notify_resolved_like") == 1


def test_distill_store_init_single_authority(tmp_path):
    from src.ai.distill import ExampleStore
    from src.ai.distill_finetune import FineTuneJobStore

    store = ExampleStore(str(tmp_path / "d.db"))
    store.close()
    jobs = FineTuneJobStore(str(tmp_path / "f.db"))
    jobs.close()
    assert "open_sqlite_schema" in _src("src/common/sqlite_store.py")
    assert "executescript(_SCHEMA)" not in _src("src/ai/distill.py")
    assert "executescript(_SCHEMA)" not in _src("src/ai/distill_finetune.py")


def test_org_projects_field_validation_single_authority():
    from src.gateway.org import NodeCreateRequest, NodePatchRequest
    from src.gateway.projects import ProjectCreateRequest

    assert NodeCreateRequest(name=" 部门 ").name == "部门"
    assert NodePatchRequest(name=None).name is None
    assert ProjectCreateRequest(name=" 项目 ").name == "项目"
    with pytest.raises(Exception):
        NodeCreateRequest(name="  ")
    with pytest.raises(Exception):
        ProjectCreateRequest(name="项目", description="x" * 2001)
    src = _src("src/common/input_guard.py")
    assert "def validate_name_field" in src
    assert "def validate_description_field" in src


def test_integrations_small_wrappers_single_authority():
    from src.integrations import notion_connect
    from src.integrations.airtable_adapter import AirtableAdapter

    assert AirtableAdapter.build_formula_and() == ""
    assert AirtableAdapter.build_formula_and("a") == "a"
    assert AirtableAdapter.build_formula_or("a", "b") == "OR(a, b)"
    assert AirtableAdapter.build_formula_and("a", "b") == "AND(a, b)"
    assert notion_connect._page_out is notion_connect._database_out
    assert _src("src/integrations/asana_adapter.py").count("def _tag_task") == 1
    assert _src("src/integrations/brevo_adapter.py").count(
        "def _list_contact_action") == 1
    assert _src("src/integrations/gitlab_adapter.py").count(
        "def _pipeline_action") == 1


def test_json_loads_or_alias_single_authority():
    from src.common.json_codec import loads_or
    from src.gateway import task_ledger
    from src.permission_center import store as pc_store

    assert task_ledger._json_loads is loads_or
    assert pc_store._loads is loads_or
    assert loads_or('{"a": 1}', {}) == {"a": 1}
    assert loads_or("junk", {"d": 1}) == {"d": 1}
    assert loads_or("", []) == []
