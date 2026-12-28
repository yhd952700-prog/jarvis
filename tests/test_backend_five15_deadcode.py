"""backend-five15 分片 B：重复面/死码十查收敛等价与负测。

口径：唯一权威身份/源码断言先红后绿；行为断言基线与收敛后同绿。
刻意分离面（十查后语义/绑定不同，不强并）：
- safe_math._eval_* simpleeval 反射分派，保留；
- dual_engine sidecar_transport/_supervisor_transport/envelope 各绑
  本模块路由/错误名且属 Space 信封面（分片 A），保留；
- _require_self/_visible_accounts/_caller_scope/_owners_for 属
  账号/Space 判定面（分片 A），taskiq/Casbin/审批核销面（分片 C）、
  orphan 登记面（分片 D）均不碰；
- integrations path 式 _api_call x11 各绑厂商鉴权头/错误文案与
  传输签名，保留；get_status extras 是各厂商数据面，已走
  _build_status 唯一权威；公开零引用方法多为厂商 API 面，保留；
- _now_iso 本地时间版（preview_server/tools_local/web_research/
  upgrade.orchestrator）与紧凑版（transparency_anchor）格式不同，保留；
- singleton idempotency 按路径重开、secret_store/company_space/
  spaces 属 vault/Space 面，保留各自单例。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ _time
def test_time_variant_formats():
    from src._time import (
        utc_now_iso_aware,
        utc_now_iso_aware_seconds,
        utc_now_iso_z,
        utc_now_iso_z_seconds,
    )

    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+\+00:00",
        utc_now_iso_aware(),
    )
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z", utc_now_iso_z()
    )
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00",
        utc_now_iso_aware_seconds(),
    )
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", utc_now_iso_z_seconds()
    )


def test_time_variant_alias_identity():
    from src._time import (
        utc_now_iso_aware,
        utc_now_iso_aware_seconds,
        utc_now_iso_z,
        utc_now_iso_z_seconds,
    )
    from src.ai import connectivity, deep_research, model_config
    from src.gateway import skill_bindings, skill_draft_chain, skill_runtime
    from src.gateway import skill_store, vault
    from src.knowledge import ingest_jobs
    from src.mcp_client import store as mcp_store
    from src.observability import death_report
    from src.selfupgrade import state as selfupgrade_state
    from src.support import tickets
    from src.workers import process_supervisor

    assert tickets._now_iso is utc_now_iso_aware
    assert mcp_store._now is utc_now_iso_aware
    assert connectivity._now_iso is utc_now_iso_z
    assert skill_bindings._now is utc_now_iso_z
    assert skill_store._now is utc_now_iso_z
    assert skill_runtime._now is utc_now_iso_z
    assert death_report._now_iso is utc_now_iso_z
    assert process_supervisor._now_iso is utc_now_iso_z
    assert deep_research._now_iso is utc_now_iso_aware_seconds
    assert model_config._now_iso is utc_now_iso_aware_seconds
    assert ingest_jobs._now is utc_now_iso_aware_seconds
    assert selfupgrade_state._now is utc_now_iso_aware_seconds
    assert skill_draft_chain._now is utc_now_iso_z_seconds
    assert vault._now_iso is utc_now_iso_z_seconds


# ------------------------------------------------------------ integrations
def _cfg(name="x"):
    from src.integrations.base_adapter import AuthType, IntegrationConfig

    base = ("https://api.dropboxapi.com" if "Dropbox" in name
            else "https://example.invalid")
    return IntegrationConfig(
        name=name, base_url=base,
        auth_type=AuthType.API_KEY, api_key="k",
    )


def test_probe_connection_single_authority():
    from src.integrations.base_adapter import BaseIntegrationAdapter

    assert hasattr(BaseIntegrationAdapter, "_probe_connection")
    # 25 个探活型 test_connection 只剩一行委托，不再各写 try/门/ except。
    import glob

    for path in glob.glob(str(ROOT / "src/integrations/*_adapter.py")):
        if path.endswith("base_adapter.py"):
            continue
        text = Path(path).read_text(encoding="utf-8")
        if "def test_connection" not in text:
            continue
        body = text.split("def test_connection", 1)[1].split("\n    def ", 1)[0]
        assert "_probe_connection" in body or "_test_connection_via_token" in body, path


def test_probe_connection_behavior():
    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.base_adapter import ConnectionStatus
    from src.integrations.github_adapter import GitHubAdapter
    from src.integrations.linear_adapter import LinearAdapter
    from src.integrations.slack_adapter import SlackAdapter

    air = AirtableAdapter(_cfg("airtable"))
    assert air.test_connection() is False  # 未连接不探活
    air._status = ConnectionStatus.CONNECTED
    air._api_call = lambda path: {"id": "u1"}  # type: ignore[method-assign]
    assert air.test_connection() is True
    air._api_call = lambda path: {"nope": 1}  # type: ignore[method-assign]
    assert air.test_connection() is False

    def boom(*a, **k):
        raise RuntimeError("down")

    air._api_call = boom  # type: ignore[method-assign]
    assert air.test_connection() is False

    gh = GitHubAdapter(_cfg("github"))
    gh._status = ConnectionStatus.CONNECTED
    seen = {}
    gh._api_call = lambda m, p: seen.update(m=m, p=p) or {"login": "me"}  # type: ignore[method-assign]
    assert gh.test_connection() is True
    assert seen == {"m": "GET", "p": "user"}

    slack = SlackAdapter(_cfg("slack"))
    slack._status = ConnectionStatus.CONNECTED
    slack._api_call = lambda p: {"ok": True}  # type: ignore[method-assign]
    assert slack.test_connection() is True
    slack._api_call = lambda p: {"ok": False}  # type: ignore[method-assign]
    assert slack.test_connection() is False

    linear = LinearAdapter(_cfg("linear"))
    linear._status = ConnectionStatus.CONNECTED
    linear._graphql = lambda q: {"data": {"viewer": {"id": "1"}}}  # type: ignore[method-assign]
    assert linear.test_connection() is True


def test_verify_hmac_hex_single_authority_and_behavior():
    import hashlib
    import hmac as hmac_mod

    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.asana_adapter import AsanaAdapter
    from src.integrations.base_adapter import BaseIntegrationAdapter
    from src.integrations.brevo_adapter import BrevoAdapter
    from src.integrations.dropbox_adapter import DropboxAdapter
    from src.integrations.linear_adapter import LinearAdapter

    assert hasattr(BaseIntegrationAdapter, "_verify_hmac_hex")
    body, secret = '{"a":1}', "s3cret"
    sig = hmac_mod.new(
        secret.encode(), body.encode(), hashlib.sha256
    ).hexdigest()
    for cls in (AirtableAdapter, AsanaAdapter, BrevoAdapter,
                DropboxAdapter, LinearAdapter):
        adapter = cls(_cfg(cls.__name__))
        assert adapter.verify_webhook(body, sig, secret) is True, cls
        assert adapter.verify_webhook(body, "0" * 64, secret) is False, cls
        # 畸形签名/空密钥返回 False 不抛（Slack 硬化口径不变）。
        assert adapter.verify_webhook(body, "", secret) is False, cls
        assert adapter.verify_webhook(body, sig, "") is False, cls
        assert adapter.verify_webhook(None, sig, secret) is False, cls  # type: ignore[arg-type]
        assert adapter.verify_webhook(body, "é" * 10, secret) is False, cls
        # backend-five19: 薄包装删，verify_webhook 身份即 mixin 唯一权威
        from src.integrations.base_adapter import HmacHexWebhookMixin

        assert cls.verify_webhook is HmacHexWebhookMixin.verify_webhook, cls


# ------------------------------------------------------------- skill docs
def test_skill_write_document_uses_atomic_authority(tmp_path):
    from src.gateway.skill_bindings import SkillBindingStore
    from src.gateway.skill_store import SkillStore

    # backend-five19: _write_document 身份即 JsonDocumentStoreMixin，
    # 其实现走 atomic_write_json 唯一权威
    from src.common.atomic_write import JsonDocumentStoreMixin

    for cls in (SkillBindingStore, SkillStore):
        assert cls._write_document is JsonDocumentStoreMixin._write_document, cls
    source = (ROOT / "src/common/atomic_write.py").read_text(encoding="utf-8")
    seg = source.split("def _write_document", 1)[1].split("\n    def ", 1)[0]
    assert "atomic_write_json" in seg
    assert "mkstemp" not in seg

    store = SkillStore(str(tmp_path / "skills.json"))
    doc = {"skills": []}
    store._write_document(doc)
    import json

    written = json.loads((tmp_path / "skills.json").read_text())
    assert written["version"] == SkillStore.VERSION
    assert written["updated_at"].endswith("Z")
    assert written["skills"] == []


def test_skill_write_document_error_wrapping(tmp_path):
    from src.gateway.skill_store import SkillStore, SkillStoreError

    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    store = SkillStore(str(blocker / "skills.json"))
    with pytest.raises(SkillStoreError, match="技能库写入失败"):
        store._write_document({"skills": []})


# ---------------------------------------------------------------- providers
def test_stub_providers_single_authority(monkeypatch):
    from src.providers.llm_base import SimulatedStubProvider
    from src.providers.openai import OpenAIStubProvider
    from src.providers.self_host import SelfHostProvider

    assert issubclass(OpenAIStubProvider, SimulatedStubProvider)
    assert issubclass(SelfHostProvider, SimulatedStubProvider)
    monkeypatch.delenv("JARVIS_ALLOW_SIMULATED_EXECUTION", raising=False)
    for cls, name, model in ((OpenAIStubProvider, "openai", "openai-stub"),
                             (SelfHostProvider, "self_host", "self-host-stub")):
        provider = cls()
        assert provider.name == name and provider.type == name
        assert provider.supports("chat") is True
        assert provider.supports("nope") is False
        health = provider.health_check()
        assert health["status"] == "unavailable"
        assert health["provider"] == name
        assert health["reason"] == "not_configured"
        with pytest.raises(Exception) as excinfo:
            provider.chat([{"role": "user", "content": "hi there"}])
        assert getattr(excinfo.value, "provider", name) == name
        monkeypatch.setenv("JARVIS_ALLOW_SIMULATED_EXECUTION", "1")
        out = provider.chat([{"role": "user", "content": "hi there"}])
        assert out["model"] == model and out["simulated"] is True
        assert out["usage"]["completion_tokens"] == 2
        assert provider.generate("a b c")["usage"]["prompt_tokens"] == 3
        emb = provider.embeddings(["x"], dimension=4)
        assert emb["data"][0]["embedding"] == [0.0] * 4
        assert provider.health_check()["status"] == "simulated"
        monkeypatch.delenv("JARVIS_ALLOW_SIMULATED_EXECUTION", raising=False)


# ------------------------------------------------------------------- tasks
def test_next_local_hour_run_single_authority():
    from datetime import datetime, timedelta, timezone

    from src.tasks.content_patrol import next_content_patrol_run, patrol_hour
    from src.tasks.daily_summary import next_daily_summary_run, summary_hour
    from src.tasks.morning_brief import brief_hour, next_morning_brief_run
    from src.tasks.reminder_time import local_timezone, next_local_hour_run

    tz = local_timezone()
    before = datetime(2026, 12, 19, 0, 30, tzinfo=tz)
    for fn, hour in ((next_content_patrol_run, patrol_hour()),
                     (next_daily_summary_run, summary_hour()),
                     (next_morning_brief_run, brief_hour())):
        got = fn(before)
        assert got == next_local_hour_run(hour, before)
        assert got.hour == hour and got.minute == 0
        assert got > before
        # 整点已过/恰在整点 -> 次日（<= 口径不变）。
        at = before.replace(hour=hour, minute=0, second=0, microsecond=0)
        if at <= before:
            at += timedelta(days=1)
        assert fn(at) == at + timedelta(days=1)
    # naive 入参按 UTC 解释（不变）。
    naive = datetime(2026, 12, 19, 12, 0)
    assert next_local_hour_run(9, naive) == next_local_hour_run(
        9, naive.replace(tzinfo=timezone.utc))


def test_pilot_bot_ensure_single_authority():
    from src.ai.content_patrol_bot import (
        content_patrol_bot_spec,
        ensure_content_patrol_bot,
    )
    from src.ai.morning_brief_bot import (
        ensure_morning_brief_bot,
        morning_brief_bot_spec,
    )
    from src.ai.pilot_bot import ensure_pilot_bot, pilot_bot_spec

    for spec_fn, ensure_fn in (
            (content_patrol_bot_spec, ensure_content_patrol_bot),
            (morning_brief_bot_spec, ensure_morning_brief_bot)):
        spec = spec_fn()
        assert spec == pilot_bot_spec(spec["name"], spec["role_description"])
        spec["default_capabilities"].append("x")
        assert spec_fn()["default_capabilities"] == []
        calls = []

        class Store:
            def create_employee(self, **kwargs):
                calls.append(kwargs)
                return kwargs["name"]

        assert ensure_fn(Store(), owner_account_id="alice") == spec_fn()["name"]
        assert calls[0]["owner_account_id"] == "alice"
        assert calls[0]["default_capabilities"] == []
        with pytest.raises(TypeError):
            ensure_fn(object())
    assert ensure_pilot_bot is not None


# ------------------------------------------------------------------- audit
def test_state_audit_single_authority(monkeypatch):
    from src.kernels.audit.state_change import make_state_auditor

    calls = []
    import src.kernels.audit as audit_pkg

    monkeypatch.setattr(
        audit_pkg, "log_event",
        lambda *a, **k: calls.append((a, k)))
    from src.ai import team_service
    from src.gateway import channels, mcp, plans

    for mod in (channels, mcp, plans, team_service):
        source = Path(mod.__file__).read_text(encoding="utf-8")
        assert "make_state_auditor" in source, mod
        mod._audit("act", principal_id="", outcome="ok",
                   details={"x": 1}, correlation_id="c1")
    assert len(calls) == 4
    args, kwargs = calls[0]
    assert args[1] == "system"  # 空 principal 回落不变
    assert args[4] == {"action": "act", "x": 1}
    assert kwargs == {"correlation_id": "c1"}

    # 审计写失败 fail-open 不抛（不变）。
    def boom(*a, **k):
        raise RuntimeError("audit down")

    monkeypatch.setattr(audit_pkg, "log_event", boom)
    channels._audit("act", principal_id="alice", outcome="ok",
                    details={}, correlation_id="c2")
    assert make_state_auditor is not None


# --------------------------------------------------------------- data paths
def test_data_store_path_authority(monkeypatch, tmp_path):
    from src.common.data_paths import (
        data_store_path,
        hidden_repo_store_path,
        repo_root,
    )

    for var in ("JARVIS_WORKSPACE_ROOT", "JARVIS_DATA_DIR", "JARVIS_FIVE15_DB"):
        monkeypatch.delenv(var, raising=False)
    assert data_store_path("x.json") == str(
        (Path.cwd() / "data" / "x.json").resolve())
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    assert data_store_path("x.json") == str(tmp_path / "x.json")
    # workspace=True 时工作区根优先于数据根（不变）。
    ws = tmp_path / "ws"
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(ws))
    assert data_store_path("x.json", workspace=True) == str(ws / "x.json")
    assert data_store_path("x.json") == str(tmp_path / "x.json")
    monkeypatch.setenv("JARVIS_FIVE15_DB", str(tmp_path / "e.db"))
    assert data_store_path(
        "x.json", env_var="JARVIS_FIVE15_DB") == str(tmp_path / "e.db")
    monkeypatch.delenv("JARVIS_DATA_DIR")
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT")
    assert hidden_repo_store_path("y.db") == str(
        (repo_root() / ".jarvis_y.db").resolve())


def test_data_store_path_sites_converted():
    sites = [
        "src/brand.py", "src/ai/key_limits.py", "src/ai/vendor_presets.py",
        "src/gateway/a2a.py", "src/gateway/account_memory.py",
        "src/gateway/org.py",
        "src/support/tickets.py", "src/tasks/reminders.py",
        "src/model_hub/store.py",
    ]
    for rel in sites:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert 'os.path.join("data"' not in text, rel
        assert "data_store_path" in text or "hidden_repo_store_path" in text, rel


# --------------------------------------------------------------- singleton
def test_lazy_singleton_authority():
    from src.common.singleton import LazySingleton

    made = []

    class Thing:
        def __init__(self):
            made.append(self)
            self.closed = False

        def close(self):
            self.closed = True

    holder = LazySingleton(Thing)
    first = holder.get()
    assert holder.get() is first and len(made) == 1
    holder.reset()
    assert first.closed is False  # 默认 reset 不 close（不变）
    assert holder.get() is not first
    closing = LazySingleton(Thing, close_on_reset=True)
    thing = closing.get()
    closing.reset()
    assert thing.closed is True
    closing.reset()  # 空 reset 不抛
    injected = Thing()
    closing.set(injected)
    assert closing.get() is injected
    closing.set(None)
    assert closing.get() is not injected


def test_singleton_sites_use_holder():
    for rel in ("src/ai/distill.py", "src/ai/key_limits.py",
                "src/ai/model_config.py", "src/ai/team_store.py",
                "src/ai/ops_console.py", "src/workbench/store.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "LazySingleton" in text, rel
        assert "global _store" not in text, rel


# ------------------------------------------------------------ record merge
def test_merge_known_fields_authority():
    from src.common.json_codec import merge_known_fields
    from src.gateway import totp
    from src.voice import voiceprint

    empty = {"a": 1, "b": 2}
    assert merge_known_fields({"a": 9, "zzz": 3}, dict(empty)) == {
        "a": 9, "b": 2}
    assert merge_known_fields(None, dict(empty)) == empty
    assert merge_known_fields("junk", dict(empty)) == empty
    for mod in (totp, voiceprint):
        source = Path(mod.__file__).read_text(encoding="utf-8")
        seg = source.split("def _get_record", 1)[1].split("\n\ndef ", 1)[0]
        # backend-five25: _get_record 收 common.atomic_write
        # get_principal_record，merge_known_fields 在该权威内调用。
        assert "get_principal_record" in seg, mod
    atomic = (ROOT / "src/common/atomic_write.py").read_text(encoding="utf-8")
    assert "merge_known_fields(" in atomic


# ---------------------------------------------------------------- dead code
def test_mcp_adapter_dead_import_removed():
    text = (ROOT / "src/adapters/mcp/mcp_adapter.py").read_text(
        encoding="utf-8")
    assert "\nimport json\n" not in text
