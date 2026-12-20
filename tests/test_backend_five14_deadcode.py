"""backend-five14 分片 C：重复面/死码十查收敛等价与负测。

口径：唯一权威身份断言（``is``）先红后绿；行为断言基线与收敛后
同绿。刻意分离面（十查后语义/绑定不同，不强并）：
- safe_math._eval_* 是 simpleeval 反射分派（动态面），保留；
- dual_engine._supervisor_transport x12 各绑本模块 sidecar 路由，
  合并会送错核，保留（十三批同判）；
- gateway a2a/a2b/a3m/a3s load_state 各绑本模块 _state_path/
  _default_state，已委托 common.atomic_write.load_json_state，保留；
- integrations _default_center x4 懒导入 connection_center
  （顶层导入会把 secret_store/vault 面拖进冷导入），保留；
- _require_self/_visible_accounts/_is_owner 属账号/Space 判定面
  （分片 B），handlers/system_jobs _audit 属 taskiq 核销面
  （分片 D），model_hub/permission_center 属审批核销面，均不碰。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------- workspace paths
def test_workspace_store_path_single_authority(monkeypatch, tmp_path):
    from src.common.data_paths import repo_root, workspace_store_path

    for var in ("JARVIS_WORKSPACE_ROOT", "JARVIS_DATA_DIR"):
        monkeypatch.delenv(var, raising=False)
    assert workspace_store_path("x.json") == str(
        (repo_root() / ".x.json").resolve()
    )
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    assert workspace_store_path("x.json") == str(tmp_path / "x.json")
    monkeypatch.setenv("JARVIS_FIVE14_DB", str(tmp_path / "explicit.db"))
    assert workspace_store_path(
        "x.json", env_var="JARVIS_FIVE14_DB"
    ) == str(tmp_path / "explicit.db")


def test_default_path_sites_use_workspace_authority(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    from src.ai import auto_pick, budget, correction_rules
    from src.ai.employee_store import EmployeeStore
    from src.artifacts.index import default_index_path
    from src.gateway import chat_tool_settings, skill_bindings, skill_store
    from src.gateway.projects import ProjectStore
    from src.gateway.task_ledger import LEDGER_FILENAME, default_ledger_path

    assert auto_pick.default_settings_path() == str(
        tmp_path / auto_pick._FILENAME
    )
    assert budget.default_path() == str(tmp_path / budget._FILENAME)
    assert budget.legacy_default_path().endswith(
        budget.legacy_store_filename(budget._FILENAME)
    )
    monkeypatch.delenv("JARVIS_CORRECTION_RULES_DB", raising=False)
    assert correction_rules.default_path() == str(
        tmp_path / correction_rules._FILENAME
    )
    assert EmployeeStore._default_store_path() == str(
        tmp_path / "jarvis_employees.json"
    )
    assert default_index_path() == str(tmp_path / "jarvis_artifacts.db")
    assert chat_tool_settings.settings_path() == str(
        tmp_path / chat_tool_settings.SETTINGS_FILENAME
    )
    assert ProjectStore._default_path() == str(
        tmp_path / "jarvis_projects.json"
    )
    assert skill_bindings.SkillBindingStore._default_store_path() == str(
        tmp_path / "jarvis_skill_bindings.json"
    )
    assert skill_store.SkillStore._default_store_path() == str(
        tmp_path / "jarvis_skills.json"
    )
    monkeypatch.delenv("JARVIS_TASK_LEDGER_DB", raising=False)
    assert default_ledger_path() == str(tmp_path / LEDGER_FILENAME)


# ------------------------------------------------------------- sqlite
def test_sqlite_close_tx_connect_single_authority(tmp_path):
    from src.ai.team_store import TeamStore as AiTeamStore
    from src.common.sqlite_store import (
        SqliteCloseMixin,
        SqlitePathConnectMixin,
        SqliteTxMixin,
    )
    from src.gateway.meetings import WrapupStore
    from src.gateway.task_ledger import TaskLedger
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.task_drafts import TaskDraftStore
    from src.tasks.routines import RoutineStore
    from src.tasks.teach import TeachStore
    from src.team.store import TeamStore
    from src.workflow.store import WorkflowStore

    for cls in (AiTeamStore, RoutineStore, TeachStore):
        assert cls.close is SqliteCloseMixin.close, cls
    for cls in (TaskLedger, WorkflowStore):
        assert cls.close is SqliteCloseMixin.close, cls
        assert cls._tx is SqliteTxMixin._tx, cls
    for cls in (WrapupStore, TaskDraftStore, TeamStore, ConnectAppsService):
        assert cls._connect is SqlitePathConnectMixin._connect, cls
        assert cls._conn is SqlitePathConnectMixin._connect, cls

    # 行为：close 幂等、_tx 提交/回滚、_connect row_factory。
    store = AiTeamStore(str(tmp_path / "team.db"))
    store.close()
    store.close()
    assert store._conn is None

    ledger = TaskLedger(str(tmp_path / "ledger.db"))
    with ledger._tx() as conn:
        conn.execute("CREATE TABLE t (v INTEGER)")
        conn.execute("INSERT INTO t VALUES (1)")
    with pytest.raises(RuntimeError):
        with ledger._tx() as conn:
            conn.execute("INSERT INTO t VALUES (2)")
            raise RuntimeError("boom")
    rows = ledger._connection().execute("SELECT v FROM t").fetchall()
    assert [r[0] for r in rows] == [1]
    ledger.close()

    drafts = TaskDraftStore(str(tmp_path / "drafts.db"))
    with drafts._connect() as conn:
        assert conn.row_factory is sqlite3.Row


# ---------------------------------------------------------- coded error
def test_coded_error_single_authority():
    from src.ai.governance_control import GovernanceError
    from src.common.coded_error import CodedError
    from src.gateway.task_ledger import LedgerError
    from src.kernels.identity._accounts import AccountError
    from src.tasks.agent_goal import AgentGoalError
    from src.tasks.routines import RoutineError
    from src.workflow.store import StoreError

    for cls in (
        GovernanceError,
        LedgerError,
        AgentGoalError,
        RoutineError,
        StoreError,
        AccountError,
    ):
        assert issubclass(cls, CodedError), cls
        assert cls.__init__ is CodedError.__init__, cls
        err = cls(403, "some_code", "中性文案")
        assert (err.status_code, err.code, err.message) == (
            403,
            "some_code",
            "中性文案",
        )
        assert str(err) == "中性文案"
        assert err.detail() == {"code": "some_code", "message": "中性文案"}
    # 既有基类语义不回退。
    assert issubclass(AgentGoalError, RuntimeError)
    assert issubclass(RoutineError, RuntimeError)
    assert AccountError(404, "c", "m", hint=1).extra == {"hint": 1}


# --------------------------------------------------------- dated archive
def test_dated_archive_single_authority(tmp_path):
    from src.tasks.content_patrol import ContentPatrolArchive
    from src.tasks.daily_summary import DailySummaryArchive
    from src.tasks.dated_archive import DatedArchive
    from src.tasks.morning_brief import MorningBriefArchive

    assert ContentPatrolArchive.save_report is DatedArchive.save
    assert ContentPatrolArchive.load_report is DatedArchive.load
    assert MorningBriefArchive.save_brief is DatedArchive.save
    assert MorningBriefArchive.load_brief is DatedArchive.load
    for cls in (ContentPatrolArchive, MorningBriefArchive, DailySummaryArchive):
        assert cls.list_dates is DatedArchive.list_dates, cls
        assert cls.record_run is DatedArchive.record_run, cls
        assert cls.list_runs is DatedArchive.list_runs, cls

    archive = DailySummaryArchive(tmp_path / "daily")
    assert archive.load("2026-12-19") is None
    archive.save("2026-12-19", "正文")
    archive.save("2026-12-18", "旧")
    assert archive.load("2026-12-19") == "正文"
    assert archive.list_dates() == ["2026-12-18", "2026-12-19"]
    archive.record_run({"ok": True})
    (archive.root / "runs.jsonl").write_text(
        '{"ok": true}\nnot-json\n{"ok": false}\n', encoding="utf-8"
    )
    assert archive.list_runs() == [{"ok": True}, {"ok": False}]
    assert archive.list_runs(limit=1) == [{"ok": False}]


# ------------------------------------------------- double singleton stores
def test_package_store_singletons_single_authority():
    import src.audit as audit_pkg
    import src.audit.store as audit_store
    import src.observability as obs_pkg
    import src.observability.store as obs_store
    import src.plugins.dependencies as deps_pkg
    import src.plugins.dependencies.store as deps_store
    import src.plugins.marketplace as market_pkg
    import src.plugins.marketplace.store as market_store
    import src.plugins.sandbox as sandbox_pkg
    import src.plugins.sandbox.store as sandbox_store

    pairs = [
        (audit_pkg, audit_store, ["get_audit_store", "emit", "emit_simple"]),
        (
            obs_pkg,
            obs_store,
            ["get_observability_store", "emit_span", "emit_metric"],
        ),
        (
            deps_pkg,
            deps_store,
            [
                "get_dependencies_store",
                "register_dep",
                "get_deps",
                "list_deps",
                "get_conflict",
            ],
        ),
        (
            market_pkg,
            market_store,
            ["get_marketplace_store", "register", "get", "list"],
        ),
        (
            sandbox_pkg,
            sandbox_store,
            ["get_sandbox_store", "create_context", "store_result"],
        ),
    ]
    for pkg, store_mod, names in pairs:
        for name in names:
            assert getattr(pkg, name) is getattr(store_mod, name), (
                pkg.__name__,
                name,
            )
        # 包面不再自带第二份单例槽。
        assert "_default_store" not in vars(pkg), pkg.__name__


# ------------------------------------------------------------ misc groups
def test_routines_audit_single_authority():
    from src.gateway import routines as gateway_routines
    from src.tasks import routines as task_routines

    assert gateway_routines._audit is task_routines.audit_routine_event
    assert task_routines._audit is task_routines.audit_routine_event


def test_canonical_bytes_single_authority():
    from src.common.hash_chain import canonical_bytes as authority
    from src.kernels.audit import dual_signature

    assert dual_signature.canonical_bytes is authority
    # 字节形不变：排序键、紧凑分隔、ensure_ascii 默认。
    assert authority({"b": 1, "a": "é"}) == b'{"a":"\\u00e9","b":1}'


def test_logging_rollover_append_single_authority(tmp_path):
    from src import logging_config

    handler = logging_config.MultiProcessRotatingFileHandler(
        str(tmp_path / "a.log"), maxBytes=10, backupCount=1
    )
    writer = logging_config.RotatingTextWriter(
        str(tmp_path / "b.log"), maxBytes=10, backupCount=1
    )
    try:
        for obj in (handler, writer):
            assert obj._needs_rollover(1) is False  # 文件不存在/为空
            obj._append("12345678")
            assert obj._needs_rollover(3) is True
            assert obj._needs_rollover(2) is False
    finally:
        handler.close()
    # 两类的方法体只剩委托：源码各一份判定实现。
    source = (ROOT / "src/logging_config.py").read_text(encoding="utf-8")
    assert source.count("size + incoming > self.maxBytes") == 0
    assert source.count("def _rollover_needed") == 1
    assert source.count("def _append_log_text") == 1


def test_marketplace_update_is_register():
    from src.plugins.marketplace.store import PluginMarketplaceStore

    assert PluginMarketplaceStore.update is PluginMarketplaceStore.register


def test_resilience_config_single_authority():
    from src.resilience.bulkhead import Bulkhead
    from src.resilience.circuit_breaker import CircuitBreaker
    from src.resilience.decorator import CallDecoratorMixin
    from src.resilience.rate_limiter import TokenBucketRateLimiter
    from src.resilience.retry import Retry

    for cls in (Bulkhead, CircuitBreaker, TokenBucketRateLimiter, Retry):
        assert cls.config is CallDecoratorMixin.config, cls
        instance = cls()
        assert instance.config is instance._config


def test_token_only_adapters_single_authority():
    from src.integrations.base_adapter import BaseIntegrationAdapter
    from src.integrations.google_sheets_adapter import GoogleSheetsAdapter
    from src.integrations.meta_social_adapter import MetaSocialAdapter

    for cls in (GoogleSheetsAdapter, MetaSocialAdapter):
        source = Path(
            __import__(cls.__module__, fromlist=["x"]).__file__
        ).read_text(encoding="utf-8")
        assert "_connect_via_token" in source, cls
        assert "_test_connection_via_token" in source, cls
    assert hasattr(BaseIntegrationAdapter, "_connect_via_token")
    assert hasattr(BaseIntegrationAdapter, "_test_connection_via_token")


def test_google_httpx_client_single_authority():
    from src.common.http_client import httpx_client
    from src.integrations import google_drive, google_workspace

    assert google_drive._client is httpx_client
    assert google_workspace._client is httpx_client
    import httpx

    transport = httpx.MockTransport(lambda request: httpx.Response(200))
    client = httpx_client(transport)
    try:
        assert client.timeout.read == 20.0
        assert client.get("https://example.invalid/").status_code == 200
    finally:
        client.close()
