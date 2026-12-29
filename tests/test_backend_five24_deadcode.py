"""backend-five24 分片 B：近重复语义面继续收敛等价与负测。

AST 归一化全扫 src（12699 个 >=6 行函数）：精确重复 26 组/102 函数、
常量抽象 81 组/236 函数、名字抽象新增 46 组，逐组核对后只收敛
可诚实收敛的语义重复，公开名全保留：

1. network_gateway A2A/MCP 适配器、pipelines Sum/Average 聚合器、
   providers 三家缓存 client close、ada 两未实现面、sandbox
   create/update context 与 monty/restricted unavailable 结果、
   kernels registry 四路 lifecycle drive 各收单判定。
2. thread_stop 探针循环/起线程收 mixin（disk/memory/pet/tray）；
   scheduler_host 握手 env 收 env_parse；deep_merge 收
   json_codec；space_id 格式收 input_guard；epoch 文本收 _time；
   principals store fail-closed 读收 atomic_write；calendar/ledger
   补列迁移收 sqlite_store.ensure_column。
3. reminders has_*、permission get_*、workbench reorder_*、
   workflow set_run_*、knowledge document_owner/space、
   distribution redis/etcd require-client、root_of_trust 读钥、
   audit pinpoint scan、mcp enable/disable、skill_draft _audit、
   audit_logger log_*、model_registry filter_by_*、validation
   add_error/warning、ai_management 幂等 POST 五处、
   workbench 群聊四动作各收单权威。

刻意分离：dual_engine 契约变体（20 模块包装 + artifact/
descriptive/series/routines/security/computer 变体，历批登记）、
Space/账号/审批判定面（_caller_scope/_owners_for/
_validated_space_id/_can_decide/_require_approval/approvals 与
plans/gate/permission approve-reject、calendar delete
account_ids、connections drafts、selfmod confirm_*，分片 A 面）、
抽象契约方法（pipelines/model_gateway/sandbox cleanup 等接口面
非重复实现）、kernel 全局单例 get_*（测试复位缝）、channels/
email_rules 与各 default path 包装（已走唯一权威、包装是绑定
面）、monday archive_*（GraphQL 字面）、compliance 字段面、
integrations 厂商 API 面（get_status/list_*/create_*）、
knowledge 取消异常两基类、resilience metrics（无共同基类的一行
拷贝构造）、emit metric 懒加载（可选指标绑定面）、license/sync
落点（default_data_file 回落 resolve 语义差）。
"""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# ---------------------------------------------------------- adapters / pipelines
def test_network_adapters_single_authority():
    from src.ai.network_gateway import A2AAdapter, LocalMCPDeliveryAdapter
    from src.kernels.network import AdapterConfig, Message, ProtocolType

    assert A2AAdapter.send is LocalMCPDeliveryAdapter.send
    assert A2AAdapter.register_handler is LocalMCPDeliveryAdapter.register_handler
    for cls, label in ((A2AAdapter, "A2A"), (LocalMCPDeliveryAdapter, "MCP")):
        adapter = cls()
        msg = Message(source="a", destination="b", content={"x": 1})
        assert adapter.send(msg) is False
        assert msg.metadata["error"] == "transport not configured"
        seen = []
        adapter.register_handler("b", seen.append)
        msg2 = Message(source="a", destination="b", content={"x": 2})
        assert adapter.send(msg2) is True and seen[0].content == {"x": 2}
        cfg = AdapterConfig(
            name="x", protocol=ProtocolType.A2A, endpoint="https://e.invalid",  # network-check-f scheme
            config={"transport": {"enabled": True, "endpoint": "https://e.invalid"}})
        msg3 = Message(source="a", destination="b", content={})
        assert cls(cfg).send(msg3) is False
        assert msg3.metadata["error"] == (
            f"real {label} transport not implemented in this build")
        assert adapter.receive() is None


def test_field_aggregators_single_authority():
    from src.pipelines.aggregation import AverageAggregator, SumAggregator

    s = SumAggregator("amt", group_by="g")
    a = AverageAggregator("amt")
    assert (s.name, s.output_field, s.group_by) == ("SumAggregator", "amt_sum", "g")
    assert (a.name, a.output_field, a.group_by) == ("AverageAggregator", "amt_avg", None)
    assert SumAggregator.__init__ is AverageAggregator.__init__
    assert SumAggregator("amt", output_field="o", name="n").output_field == "o"


def test_provider_close_cached_client_single_authority():
    from src.ai.providers import AnthropicProvider, GoogleProvider, OpenAIProvider

    for cls in (OpenAIProvider, AnthropicProvider, GoogleProvider):
        assert "def _close_cached_client" in _src("src/ai/providers.py")
        assert cls.close.__code__.co_firstlineno > 0
    src = _src("src/ai/providers.py")
    assert src.count("client, self._client = self._client, None") == 1

    class _Boom:
        def close(self):
            raise RuntimeError("boom")

    for cls, kwargs in (
        (OpenAIProvider, {}), (AnthropicProvider, {}), (GoogleProvider, {}),
    ):
        provider = cls("p", "m", api_key="k", **kwargs)
        provider._client = _Boom()
        provider.close()  # 不抛
        assert provider._client is None
        provider.close()  # 幂等
    google = GoogleProvider("p", "m", api_key="k")
    google._client_base_url = "https://e.invalid"
    google.close()
    assert google._client_base_url == ""


def test_ada_not_implemented_single_authority():
    from src.ai.ada import ComputeEngine as AdaEngine

    engine = AdaEngine.__new__(AdaEngine)
    r1 = engine.run_sql("select 1")
    r2 = engine.visualize([1])
    assert r1.success is False and r1.execution_id.startswith("ada-sql-")
    assert r1.backend_info == {"engine": "ada", "capability": "sql"}
    assert "SQL engine not available" in r1.error
    assert r2.success is False and r2.execution_id.startswith("ada-viz-")
    assert r2.backend_info == {"engine": "ada", "capability": "visualization"}
    assert _src("src/ai/ada.py").count("ExecutionResult(") == 1


# ---------------------------------------------------------- thread stop
def test_thread_stop_probe_and_spawn_single_authority():
    from src.common.thread_stop import StoppableThreadMixin
    from src.desktop.tray_state import TrayStatePoller

    assert issubclass(TrayStatePoller, StoppableThreadMixin)
    for rel in ("src/common/disk_pressure.py", "src/gateway/memory_watchdog.py",
                "src/desktop/tray_state.py"):
        assert "while not self._stop.is_set" not in _src(rel) or "def _run" in _src(rel)
    assert _src("src/common/disk_pressure.py").count("_start_probe") == 1
    assert _src("src/gateway/memory_watchdog.py").count("_start_probe") == 1

    class Probe(StoppableThreadMixin):
        def __init__(self):
            self._stop = threading.Event()
            self._thread = None
            self.interval_s = 0.01
            self.calls = 0

        def check_once(self):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("probe boom")
            self._stop.set()
            return "ok"

    import logging
    probe = Probe()
    assert probe._start_probe(
        name="t-probe", failure_message="probe failed",
        log=logging.getLogger("test-five24")) is True
    probe._thread.join(timeout=5)
    assert probe.calls >= 2  # 异常不杀循环
    # 已在跑时不重复起
    probe2 = Probe()
    probe2._stop.set()
    assert probe2._spawn_thread("t2", lambda: None, clear_stop=True) is True
    probe2._thread.join(timeout=5)
    assert not probe2._stop.is_set()


# ---------------------------------------------------------- sandbox / kernels registry
def test_sandbox_context_and_unavailable_single_authority(tmp_path):
    from src.plugins.sandbox.backends.base import SandboxBackendBase
    from src.plugins.sandbox.backends.monty_backend import MontyBackend
    from src.plugins.sandbox.backends.restricted_python_backend import (
        RestrictedPythonBackend,
    )
    from src.plugins.sandbox.models import SandboxExecutionContext
    from src.plugins.sandbox.store import PluginSandboxStore

    assert MontyBackend._unavailable_result is SandboxBackendBase._unavailable_result
    assert (RestrictedPythonBackend._unavailable_result
            is SandboxBackendBase._unavailable_result)
    for cls, default in ((MontyBackend, "monty is unavailable"),
                         (RestrictedPythonBackend, "RestrictedPython is unavailable")):
        backend = cls.__new__(cls)
        backend._unavailable_reason = None
        result = backend._unavailable_result("e1")
        assert result.success is False and result.error == default
        backend._unavailable_reason = "probe failed"
        assert backend._unavailable_result("e2").error == "probe failed"

    store = PluginSandboxStore(str(tmp_path / "sandbox.json"))
    ctx = SandboxExecutionContext("p", "s", execution_id="e1")
    assert store.create_context(ctx) == "e1"
    ctx2 = SandboxExecutionContext("p2", "s", execution_id="e1")
    assert store.update_context(ctx2) == "e1"
    assert store.get_context("e1").plugin_id == "p2"
    assert _src("src/plugins/sandbox/store.py").count("self._contexts[eid] = context") == 1


def test_kernels_registry_drive_single_authority(monkeypatch):
    from src.kernels import _registry as reg

    calls = []

    class _Inst:
        def initialize(self):
            calls.append("initialize")

        def shutdown(self):
            raise RuntimeError("down boom")

        def pause(self):
            calls.append("pause")

        def resume(self):
            calls.append("resume")

    class _Entry:
        def __init__(self, name, inst, reason=""):
            self.name, self._inst, self.reason = name, inst, reason

        def accessor(self):
            return self._inst

    monkeypatch.setattr(reg, "KERNEL_ENTRIES", [
        _Entry("a", _Inst()), _Entry("b", None), _Entry("c", None, "no single")])
    assert reg.initialize_all() == {
        "initialized": ["a"], "skipped_not_present": ["b"],
        "no_canonical_instance": ["c"], "errors": []}
    out = reg.shutdown_all()
    assert out["shutdown"] == [] and out["errors"] == [
        {"name": "a", "error": "down boom"}]
    assert reg.pause_all()["paused"] == ["a"]
    assert reg.resume_all()["resumed"] == ["a"]
    assert calls == ["initialize", "pause", "resume"]
    assert _src("src/kernels/_registry.py").count("for entry in judged_entries(KERNEL_ENTRIES") == 3


# ---------------------------------------------------------- env / merge / space / time
def test_scheduler_handshake_env_single_authority(monkeypatch):
    from src.tasks import scheduler_host as sh

    monkeypatch.delenv("JARVIS_SCHEDULER_HANDSHAKE_TOTAL_S", raising=False)
    monkeypatch.delenv("JARVIS_SCHEDULER_HANDSHAKE_ATTEMPTS", raising=False)
    assert sh._handshake_total_seconds() == sh.START_HANDSHAKE_TOTAL_SECONDS
    assert sh._handshake_attempts() == sh.START_HANDSHAKE_ATTEMPTS
    monkeypatch.setenv("JARVIS_SCHEDULER_HANDSHAKE_TOTAL_S", "0.5")
    monkeypatch.setenv("JARVIS_SCHEDULER_HANDSHAKE_ATTEMPTS", "0")
    assert sh._handshake_total_seconds() == 1.0  # clamp 下限
    assert sh._handshake_attempts() == 1
    monkeypatch.setenv("JARVIS_SCHEDULER_HANDSHAKE_TOTAL_S", "junk")
    monkeypatch.setenv("JARVIS_SCHEDULER_HANDSHAKE_ATTEMPTS", "junk")
    assert sh._handshake_total_seconds() == sh.START_HANDSHAKE_TOTAL_SECONDS
    assert sh._handshake_attempts() == sh.START_HANDSHAKE_ATTEMPTS
    src = _src("src/tasks/scheduler_host.py")
    assert "env_clamped_float" in src and "env_int" in src
    assert "os.environ.get(\"JARVIS_SCHEDULER_HANDSHAKE" not in src


def test_deep_merge_single_authority():
    from src.common.json_codec import deep_merge
    from src.knowledge import embedding

    assert "deep_merge as _deep_merge" in _src("src/gateway/main.py")
    assert embedding._merge is deep_merge
    base = {"a": {"x": 1, "y": 2}, "b": 1}
    assert deep_merge(base, {"a": {"y": 3}, "c": 4}) == {
        "a": {"x": 1, "y": 3}, "b": 1, "c": 4}
    assert base == {"a": {"x": 1, "y": 2}, "b": 1}  # 不改 base
    assert deep_merge({"a": 1}, None) == {"a": 1}
    assert deep_merge({"a": {"x": 1}}, {"a": 5}) == {"a": 5}


def test_normalize_optional_space_id_single_authority():
    from src.common.input_guard import normalize_optional_space_id
    from src.model_gateway import provider_normalization as pn
    from src.tasks import local_scheduler as ls

    assert pn._normalize_scope is normalize_optional_space_id
    assert ls._validate_space_id is normalize_optional_space_id
    assert normalize_optional_space_id(None) is None
    assert normalize_optional_space_id("  sp-1 ") == "sp-1"
    for bad in ("", "   ", 123):
        with pytest.raises(ValueError, match="space_id must be a non-empty"):
            normalize_optional_space_id(bad)
    reg = pn.ProviderRegistration(provider_id="openai", space_id=" sp ")
    assert reg.space_id == "sp"
    with pytest.raises(ValueError, match="space_id must be a non-empty"):
        pn.ProviderRegistration(provider_id="openai", space_id="  ")


def test_epoch_local_text_single_authority():
    from src._time import epoch_local_text_or_none
    from src.gateway import approvals, workflow

    assert "_text_time = epoch_local_text_or_none" in _src("src/gateway/approvals.py")
    assert workflow._iso is epoch_local_text_or_none
    assert epoch_local_text_or_none(None) is None
    assert epoch_local_text_or_none("") is None
    assert epoch_local_text_or_none("junk") is None
    text = epoch_local_text_or_none(0)
    assert text is not None and len(text) == 19 and text[4] == "-"


# ---------------------------------------------------------- stores
def test_principals_store_load_single_authority(tmp_path, monkeypatch):
    from src.common.atomic_write import load_principals_store
    from src.gateway import totp
    from src.voice import voiceprint

    path = tmp_path / "store.json"
    assert load_principals_store(path, label="TOTP ", error_type=ValueError) == {
        "version": 1, "principals": {}}
    path.write_text(json.dumps({"version": 1, "principals": {"a": {}}}),
                    encoding="utf-8")
    assert load_principals_store(
        path, label="TOTP ", error_type=ValueError)["principals"] == {"a": {}}
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError, match="TOTP 记录文件损坏，拒绝读写"):
        load_principals_store(path, label="TOTP ", error_type=ValueError)
    path.write_text(json.dumps({"principals": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="声纹记录文件格式不对，拒绝读写"):
        load_principals_store(path, label="声纹", error_type=ValueError)

    for mod, label in ((totp, "TOTP "), (voiceprint, "声纹")):
        target = tmp_path / f"{label.strip()}.json"
        monkeypatch.setattr(mod, "store_path", lambda t=target: str(t))
        assert mod._load_store() == {"version": 1, "principals": {}}
        target.write_text("{broken", encoding="utf-8")
        with pytest.raises(Exception, match=f"{label}记录文件损坏"):
            mod._load_store()
    assert "load_principals_store" in _src("src/gateway/totp.py")
    assert "load_principals_store" in _src("src/voice/voiceprint.py")


def test_calendar_ledger_ensure_column_single_authority(tmp_path):
    from src.calendar_ledger.calendar_store import CalendarStore
    from src.calendar_ledger.ledger import LedgerStore
    from src.common.sqlite_store import ensure_column

    assert "def ensure_column" in _src("src/common/sqlite_store.py")
    for rel in ("src/calendar_ledger/calendar_store.py",
                "src/calendar_ledger/ledger.py"):
        assert "PRAGMA table_info" not in _src(rel)
        assert "ensure_column" in _src(rel)

    # 旧库无 account_id 列 -> 打开即补列，旧行留空串
    for cls, table, ddl in (
        (CalendarStore, "calendar_events",
         "CREATE TABLE calendar_events (id TEXT PRIMARY KEY, title TEXT NOT NULL,"
         " start TEXT NOT NULL, end TEXT, location TEXT NOT NULL DEFAULT '',"
         " description TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'local',"
         " uid TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)"),
        (LedgerStore, "expenses",
         "CREATE TABLE expenses (id TEXT PRIMARY KEY, occurred_on TEXT NOT NULL,"
         " amount_cents INTEGER NOT NULL, category TEXT NOT NULL,"
         " merchant TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',"
         " source TEXT NOT NULL DEFAULT 'manual', ocr_text TEXT NOT NULL DEFAULT '',"
         " created_at TEXT NOT NULL)"),
    ):
        db = tmp_path / f"{table}.db"
        conn = sqlite3.connect(db)
        conn.execute(ddl)
        conn.commit()
        conn.close()
        store = cls(str(db)) if cls is CalendarStore else cls(str(db))
        with store._connect() as c:
            cols = [r[1] for r in c.execute(f"PRAGMA table_info({table})")]
        assert "account_id" in cols
        store.close() if hasattr(store, "close") else None

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (id TEXT)")
    ensure_column(conn, "t", "extra", "TEXT NOT NULL DEFAULT ''")
    ensure_column(conn, "t", "extra", "TEXT NOT NULL DEFAULT ''")  # 幂等
    assert [r[1] for r in conn.execute("PRAGMA table_info(t)")] == ["id", "extra"]


def test_reminders_has_status_single_authority(tmp_path):
    from src.tasks.reminders import ReminderStore

    store = ReminderStore(str(tmp_path / "reminders.db"))
    try:
        assert store.has_delivered("r1", "snooze:o1") is False
        assert store.has_recorded("r1", "snooze:o1") is False
        with store._lock:
            store._conn.execute(
                "INSERT INTO reminder_deliveries"
                " (reminder_id, user_id, occurrence, status, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                ("r1", "u1", "snooze:o1", "missed", "2026-01-01"))
            store._conn.commit()
        assert store.has_delivered("r1", "snooze:o1") is False
        assert store.has_recorded("r1", "snooze:o1") is True
    finally:
        store.close()
    assert _src("src/tasks/reminders.py").count(
        "SELECT 1 FROM reminder_deliveries") == 1


def test_permission_store_get_rules_row_single_authority(tmp_path):
    from src.permission_center.store import PermissionCenterStore

    store = PermissionCenterStore(str(tmp_path / "perm.db"))
    try:
        assert store.get_policy("nope") is None
        assert store.get_agent_approval("nope") is None
        with store._tx() as conn:
            conn.execute(
                "INSERT INTO approval_policies"
                " (policy_id, name, rules, created_at, updated_at)"
                " VALUES (?, ?, ?, '', '')", ("p1", "P", json.dumps({"a": 1})))
            conn.execute(
                "INSERT INTO agent_approvals (agent_id, rules, updated_at)"
                " VALUES (?, ?, '')", ("a1", json.dumps({"b": 2})))
        assert store.get_policy("p1")["rules"] == {"a": 1}
        assert store.get_agent_approval("a1")["rules"] == {"b": 2}
    finally:
        store.close() if hasattr(store, "close") else None
    assert _src("src/permission_center/store.py").count("_get_rules_row") >= 3


def test_workbench_reorder_single_authority(tmp_path):
    from src.workbench.store import WorkbenchStore

    store = WorkbenchStore(str(tmp_path / "wb.db"))
    try:
        with store._lock, store._connect() as conn:
            conn.execute(
                "INSERT INTO bots (id, owner, name, order_index, created_at, updated_at)"
                " VALUES ('b1', 'o1', 'B1', 9, '', ''),"
                " ('b2', 'o1', 'B2', 9, '', ''), ('b3', 'o2', 'B3', 9, '', '')")
            conn.execute(
                "INSERT INTO bot_groups"
                " (id, owner, name, order_index, created_at, updated_at)"
                " VALUES ('g1', 'o1', 'G1', 9, '', ''),"
                " ('g2', 'o1', 'G2', 9, '', '')")
            conn.commit()
        store.reorder_bots(["o1"], ["b2", "b1", "b3"])
        store.reorder_groups(["o1"], ["g2", "g1"])
        with store._connect() as conn:
            bots = dict(conn.execute("SELECT id, order_index FROM bots"))
            groups = dict(conn.execute("SELECT id, order_index FROM bot_groups"))
        assert bots == {"b2": 0, "b1": 1, "b3": 9}  # 他 owner 不动
        assert groups == {"g2": 0, "g1": 1}
    finally:
        store.close() if hasattr(store, "close") else None
    assert _src("src/workbench/store.py").count("SET order_index") == 1


def test_workflow_set_run_single_authority(tmp_path):
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(str(tmp_path / "wf.db"))
    try:
        with store._tx() as conn:
            conn.execute(
                "INSERT INTO workflow_runs (run_id, def_id, def_version,"
                " definition_json, name, status, created_at, updated_at)"
                " VALUES ('r1', 'd1', 1, '{}', 'n', 'running', 0, 0)")
        store.set_run_node("r1", "node-a")
        run = store.get_run("r1") if hasattr(store, "get_run") else None
        if run is None:
            with store._tx() as conn:
                row = conn.execute(
                    "SELECT status, current_node_id FROM workflow_runs"
                    " WHERE run_id='r1'").fetchone()
            assert tuple(row) == ("running", "node-a")
        store.set_run_waiting_approval("r1", "node-b")
        with store._tx() as conn:
            row = conn.execute(
                "SELECT status, current_node_id FROM workflow_runs"
                " WHERE run_id='r1'").fetchone()
        assert tuple(row) == ("waiting_approval", "node-b")
    finally:
        store.close() if hasattr(store, "close") else None
    assert _src("src/workflow/store.py").count("_update_run_node") >= 3


# ---------------------------------------------------------- misc single authority
def test_root_of_trust_load_key_single_authority(tmp_path, monkeypatch):
    from src.kernels.audit import root_of_trust as rot

    key = tmp_path / "k.pem"
    key.write_bytes(b"PEM")
    assert rot.load_rot_private_key(str(key)) == b"PEM"
    assert rot.load_rot_public_key(str(key)) == b"PEM"
    monkeypatch.delenv(rot.ROOT_TRUST_KEY_ENV, raising=False)
    monkeypatch.delenv(rot.ROOT_TRUST_PUBKEY_ENV, raising=False)
    assert rot.load_rot_private_key() is None
    assert rot.load_rot_public_key() is None
    with pytest.raises(FileNotFoundError, match="points to a missing key"):
        rot.load_rot_private_key(str(tmp_path / "missing.pem"))
    assert _src("src/kernels/audit/root_of_trust.py").count("points to a missing key") == 1


def test_distribution_require_client_single_authority():
    from src.distribution.coordination import (
        CoordinationUnavailableError,
        EtcdLease,
        RedisLease,
    )

    for cls, label in ((RedisLease, "Redis"), (EtcdLease, "etcd")):
        lease = cls.__new__(cls)
        lease._client = None
        with pytest.raises(CoordinationUnavailableError, match=f"{label} coordination"):
            lease._client_or_raise if cls is RedisLease else lease._kv
        lease._client = object()
        got = lease._client_or_raise if cls is RedisLease else lease._kv
        assert got is lease._client
    assert _src("src/distribution/coordination.py").count(
        "coordination backend is not connected") == 1


def test_knowledge_document_field_single_authority(monkeypatch):
    from src.knowledge.documents import KnowledgeDocumentService as DocumentService

    svc = DocumentService.__new__(DocumentService)

    class _Store:
        def get_document_chunks(self, document_id):
            if document_id == "missing":
                return []
            return [{"owner_account_id": " o1 ", "space_id": " sp1 "}]

    monkeypatch.setattr(svc, "_store", lambda: _Store())
    assert svc.document_owner("d1") == "o1"
    assert svc.document_space("d1") == "sp1"
    assert svc.document_owner("missing") is None
    assert svc.document_space("missing") is None
    assert _src("src/knowledge/documents.py").count("self._store().get_document_chunks") == 2


def test_audit_pinpoint_scan_single_authority():
    src = _src("src/gateway/audit.py")
    assert src.count("def _pinpoint_failures") == 1
    assert src.count("verify_segment(") == 2
    assert "def _scan" not in src


def test_mcp_enable_disable_single_authority():
    src = _src("src/gateway/mcp.py")
    assert src.count("def _set_server_enabled") == 1
    assert src.count("store.set_enabled(") == 1


def test_skill_draft_audit_fail_open_single_authority(monkeypatch):
    from src.gateway import skill_draft_auto, skill_draft_chain, skill_runtime

    assert "def append_audit_fail_open" in _src("src/gateway/skill_runtime.py")
    seen = []
    monkeypatch.setattr(skill_runtime, "append_audit", seen.append)
    skill_draft_auto._audit({"event": "a"})
    skill_draft_chain._audit({"event": "b"})
    assert seen == [{"event": "a"}, {"event": "b"}]

    def _boom(event):
        raise OSError("disk full")

    monkeypatch.setattr(skill_runtime, "append_audit", _boom)
    skill_draft_auto._audit({"event": "c"})  # fail-open 不抛
    skill_draft_chain._audit({"event": "d"})


def test_audit_logger_log_crypto_single_authority():
    from src.security.audit_logger import CryptoAuditLogger, CryptoOperation

    logger = CryptoAuditLogger.__new__(CryptoAuditLogger)
    seen = []
    logger.log = lambda op, **kw: seen.append((op, kw)) or "event"
    assert logger.log_encryption("AES", key_name="k") == "event"
    assert logger.log_decryption("AES") == "event"
    assert logger.log_signing("RSA") == "event"
    assert logger.log_key_generation("RSA") == "event"
    assert [op for op, _ in seen] == [
        CryptoOperation.ENCRYPT, CryptoOperation.DECRYPT,
        CryptoOperation.SIGN, CryptoOperation.KEY_GENERATE]
    assert seen[0][1]["details"] == {"algorithm": "AES"}
    assert seen[0][1]["key_name"] == "k"
    assert _src("src/security/audit_logger.py").count("details.setdefault") == 1


def test_model_registry_filter_by_single_authority():
    from src.model_gateway.model_registry_extended import ModelRegistryExtended

    from src.model_gateway.model_registry_extended import (
        Capability, GatewayModelStatus, GatewayModelTier,
        RegisteredModelExtended)
    one = RegisteredModelExtended(
        model_id="m1", model_name="one", provider="prov",
        tier=GatewayModelTier.ECONOMY,
        status=GatewayModelStatus.ACTIVE,
        capabilities={Capability.VISION})
    two = RegisteredModelExtended(
        model_id="m2", model_name="two", provider="other",
        tier=GatewayModelTier.PREMIUM,
        status=GatewayModelStatus.ACTIVE,
        capabilities={Capability.AUDIO})
    registry = ModelRegistryExtended.__new__(ModelRegistryExtended)
    registry._models = {"m1": one, "m2": two}
    assert registry.filter_by_capability(Capability.VISION) == [one]
    assert registry.filter_by_tier(GatewayModelTier.PREMIUM) == [two]
    assert registry.filter_by_status(
        GatewayModelStatus.ACTIVE) == [one, two]
    assert registry.filter_by_provider("prov") == [one]
    assert registry.filter_by_capability("missing") == []
    # One cleaned-models authority feeds all four filters.
    assert _src("src/model_gateway/model_registry_extended.py").count(
        "self._cleaned_models()") >= 4


def test_validation_add_issue_single_authority():
    from src.pipelines.validation import ValidationReport

    report = ValidationReport()
    report.add_error("f", "bad", record_index=3, value=9, validator="v")
    report.add_warning("g", "meh")
    assert len(report.errors) == 1 and report.errors[0].severity == "error"
    assert report.errors[0].record_index == 3 and report.errors[0].value == 9
    assert len(report.warnings) == 1 and report.warnings[0].severity == "warning"
    assert _src("src/pipelines/validation.py").count("ValidationIssue(") == 1


def test_ai_management_idempotent_post_single_authority():
    src = _src("src/gateway/ai_management.py")
    assert src.count("def _idempotent_post") == 1
    assert src.count("return idempotent_response(") == 1
    assert src.count("_idempotent_post(") == 6  # 定义 + 五处调用


def test_workbench_group_chat_single_authority():
    src = _src("src/gateway/workbench.py")
    assert src.count("def _update_group_chat_flag") == 1
    assert src.count("update_group_chat(") == 3
