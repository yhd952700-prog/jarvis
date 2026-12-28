"""backend-five19 分片 B：死码重复面收敛等价与负测。

十查（动态/反射/配置/插件/事件/路由/迁移/外部/Worker/构建）：
真死删 src/ai/reasoning.py（被同名包遮蔽、演绎引擎已迁
reasoning/deductive.py，包级 Reasoner 身份不变）+ 未用导入 5 处。
刻意分离：dual_engine supervisor/envelope、integrations
_require_enabled（绑各自异常/文案）、_default_center 懒导入、
safe_math 反射、local_handlers globals 动态注册、Space/账号判定面
（_require_root/_caller_scope/_owners_for 等，分片 A）、orphan 登记面
（分片 C）、compliance 各框架字段面、adapter disconnect/get_status
厂商字段面（get_status 已走 _build_status）、medium/stripe __repr__
计算字段、figma/pagerduty/shopify/stripe webhook 签名形态。
别名身份保留：cosine/data_dir/rakazo enabled 等既有单权威委托不拆。
"""
from __future__ import annotations

import hashlib
import hmac as hmac_mod
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _cfg(name="x"):
    from src.integrations.base_adapter import AuthType, IntegrationConfig

    return IntegrationConfig(
        name=name, auth_type=AuthType.API_KEY, api_key="k",
        base_url="")  # adapter default; figma pins its vendor host


# ---------------------------------------------------------- hash chain
def test_hash_chain_store_mixin_single_authority(tmp_path):
    from src.audit.store import LegacyJsonAuditStore
    from src.common.hash_chain import HashChainStoreMixin
    from src.observability.store import ObservabilityStore
    from src.plugins.sandbox.store import PluginSandboxStore
    from src.storage.backends import JSONFileBackend, StorageEntry

    for cls in (LegacyJsonAuditStore, ObservabilityStore,
                PluginSandboxStore, JSONFileBackend):
        assert issubclass(cls, HashChainStoreMixin), cls
        assert cls._build_hash_chain is HashChainStoreMixin._build_hash_chain, cls
    for cls in (ObservabilityStore,
                PluginSandboxStore, JSONFileBackend):
        assert cls.verify_integrity is HashChainStoreMixin.verify_integrity, cls

    backend = JSONFileBackend(str(tmp_path / "entries.json"))
    assert backend.verify_integrity() is True
    now = time.time()
    backend.put("k1", StorageEntry(key="k1", value={"a": 1},
                                   created_at=now, updated_at=now))
    assert backend.verify_integrity() is True
    backend._hash_alg = None
    assert backend.verify_integrity() is False
    with pytest.raises(ValueError):
        backend._build_hash_chain()
    backend._hash_alg = "sha256"
    backend._entries["k1"].value = {"a": 2}
    assert backend.verify_integrity() is False

    assert LegacyJsonAuditStore(str(tmp_path / "audit.json")).verify_integrity() is True
    assert ObservabilityStore(str(tmp_path / "obs.json")).verify_integrity() is True
    assert PluginSandboxStore(
        str(tmp_path / "sandbox.json")).verify_integrity() is True


# ---------------------------------------------------------- reasoning dead
def test_shadowed_reasoning_module_deleted():
    assert not (ROOT / "src/ai/reasoning.py").exists()
    import src.ai.reasoning as pkg
    from src.ai.reasoning.deductive import Reasoner

    assert pkg.Reasoner is Reasoner
    steps = Reasoner().deduce(["a"], [(["a"], "b")])
    assert [s.conclusion for s in steps] == ["b"]


# ---------------------------------------------------------- skill document
def test_skill_document_mixin_single_authority(tmp_path):
    from src.common.atomic_write import JsonDocumentStoreMixin
    from src.gateway.skill_bindings import SkillBindingError, SkillBindingStore
    from src.gateway.skill_store import SkillStore, SkillStoreError

    for cls in (SkillBindingStore, SkillStore):
        assert issubclass(cls, JsonDocumentStoreMixin), cls
        assert cls._load_document is JsonDocumentStoreMixin._load_document, cls
        assert cls._write_document is JsonDocumentStoreMixin._write_document, cls
        assert cls._empty_document is JsonDocumentStoreMixin._empty_document, cls

    bindings = SkillBindingStore(str(tmp_path / "bindings.json"))
    assert bindings._load_document() == {"version": 1, "bindings": []}
    bindings._write_document({"bindings": [{"skill_id": "s1"}]})
    doc = bindings._load_document()
    assert doc["bindings"][0]["skill_id"] == "s1" and doc["updated_at"]

    skills = SkillStore(str(tmp_path / "skills.json"))
    assert skills._load_document() == {"version": 1, "skills": {}}
    (tmp_path / "skills.json").write_text('{"skills": []}', encoding="utf-8")
    with pytest.raises(SkillStoreError):
        skills._load_document()
    (tmp_path / "bindings.json").write_text('{"bindings": {}}', encoding="utf-8")
    with pytest.raises(SkillBindingError):
        bindings._load_document()
    (tmp_path / "skills.json").write_text("{oops", encoding="utf-8")
    with pytest.raises(SkillStoreError):
        skills._load_document()


# ---------------------------------------------------------- persistence health
def test_persistence_health_mixin_single_authority():
    from src.security.audit_logger import CryptoAuditLogger
    from src.security.audit_policy import AuditKernel
    from src.security.persistence_health import (
        PersistenceHealth, PersistenceHealthMixin)

    for cls in (CryptoAuditLogger, AuditKernel):
        assert issubclass(cls, PersistenceHealthMixin), cls
        assert cls.persistence_health is PersistenceHealthMixin.persistence_health, cls
    assert CryptoAuditLogger(
        hwm_path=None).persistence_health() is PersistenceHealth.IDLE
    assert AuditKernel(
        hwm_path=None).persistence_health() is PersistenceHealth.IDLE


# ---------------------------------------------------------- center status
def test_center_status_single_authority(monkeypatch):
    from src.integrations import github_digest, notion_connect, slack_status
    from src.integrations.center_status import (
        center_connected, connection_status_dict)

    class Center:
        def __init__(self, entries):
            self.entries = entries
            self.calls = []

        def get(self, service_id, space_id=None):
            self.calls.append((service_id, space_id))
            return self.entries.get(service_id)

    center = Center({"notion": {"status": "connected"},
                     "slack": {"status": "invalid"},
                     "github": {"status": "connected"}})
    # B14：center_connected 走账号面判定（connect_apps.account_connected），
    # 不再读单条目状态；假中心经该缝注入，调用记录仍逐项核。
    from src.integrations import connect_apps

    def _account_connected(c, service_id, space_id=None):
        entry = c.get(service_id, space_id)
        return bool(entry and entry.get("status") == "connected")

    monkeypatch.setattr(connect_apps, "account_connected", _account_connected)
    assert center_connected(center, "notion") is True
    assert center_connected(center, "slack", space_id="sp1") is False
    assert center_connected(None, "notion") is False
    assert center.calls[-1] == ("slack", "sp1")

    class Boom:
        def get(self, service_id, space_id=None):
            raise RuntimeError("down")

    assert center_connected(Boom(), "notion") is False
    assert notion_connect.is_notion_configured(center) is True
    assert slack_status.is_slack_configured(center) is False
    monkeypatch.delenv("JARVIS_GITHUB_TOKEN", raising=False)
    assert github_digest.is_github_configured(center) is True
    for status in (notion_connect.notion_status(center),
                   slack_status.slack_status(center),
                   github_digest.github_status(center)):
        assert set(status) == {"configured", "status", "route", "route_label",
                               "risk", "source", "missing", "setup_steps"}
    assert notion_connect.notion_status(center)["source"] == "connection_center"
    assert slack_status.slack_status(center)["missing"] == ["connctr/slack"]
    assert github_digest.github_status(center)["source"] == "connection_center"
    made = connection_status_dict(
        False, route_label="L", source="", missing=["m"], setup_steps=["s"])
    assert made["status"] == "not_configured" and made["route"] == "official_api"


# ---------------------------------------------------------- webhook mixin
def test_hmac_webhook_mixin_single_authority():
    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.asana_adapter import AsanaAdapter
    from src.integrations.base_adapter import HmacHexWebhookMixin
    from src.integrations.brevo_adapter import BrevoAdapter
    from src.integrations.dropbox_adapter import DropboxAdapter
    from src.integrations.linear_adapter import LinearAdapter

    body, secret = '{"a":1}', "s3cret"
    sig = hmac_mod.new(secret.encode(), body.encode(),
                       hashlib.sha256).hexdigest()
    for cls in (AirtableAdapter, AsanaAdapter, BrevoAdapter,
                DropboxAdapter, LinearAdapter):
        assert issubclass(cls, HmacHexWebhookMixin), cls
        assert cls.verify_webhook is HmacHexWebhookMixin.verify_webhook, cls
        adapter = cls(_cfg(cls.__name__))
        assert adapter.verify_webhook(body, sig, secret) is True, cls
        assert adapter.verify_webhook(body, "0" * 64, secret) is False, cls
        assert adapter.verify_webhook(body, "", secret) is False, cls
        assert adapter.verify_webhook(None, sig, secret) is False, cls


# ---------------------------------------------------------- adapter repr
def test_adapter_repr_base_authority():
    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.asana_adapter import AsanaAdapter
    from src.integrations.base_adapter import BaseIntegrationAdapter
    from src.integrations.box_adapter import BoxAdapter
    from src.integrations.brevo_adapter import BrevoAdapter
    from src.integrations.clickup_adapter import ClickUpAdapter
    from src.integrations.confluence_adapter import ConfluenceAdapter
    from src.integrations.dropbox_adapter import DropboxAdapter
    from src.integrations.figma_adapter import FigmaAdapter
    from src.integrations.linear_adapter import LinearAdapter
    from src.integrations.monday_adapter import MondayAdapter
    from src.integrations.pagerduty_adapter import PagerDutyAdapter

    for cls in (AirtableAdapter, AsanaAdapter, BoxAdapter, BrevoAdapter,
                ClickUpAdapter, ConfluenceAdapter, DropboxAdapter,
                FigmaAdapter, LinearAdapter, MondayAdapter, PagerDutyAdapter):
        assert cls.__repr__ is BaseIntegrationAdapter.__repr__, cls
        text = repr(cls(_cfg("n1")))
        assert text.startswith(f"<{cls.__name__} name=n1 status="), text
        assert "unknown" in text, text
    linear = LinearAdapter(_cfg("lin"))
    linear._user_name = "amy"
    linear._org_name = "acme"
    assert "user=amy org=acme" in repr(linear)
    brevo = BrevoAdapter(_cfg("br"))
    brevo._account_email = "a@example.com"
    # account email is PII: repr redacts it, never the raw address
    assert "account=<邮箱>" in repr(brevo)
    assert "a@example.com" not in repr(brevo)


# ---------------------------------------------------------- env positive float
def test_env_positive_float_single_authority(monkeypatch):
    from src.common import temp_sweep
    from src.common.env_parse import env_positive_float
    from src.tasks import _queue_paths

    monkeypatch.delenv("JARVIS_TEST_POS", raising=False)
    assert env_positive_float("JARVIS_TEST_POS", 12.5) == 12.5
    monkeypatch.setenv("JARVIS_TEST_POS", " 30 ")
    assert env_positive_float("JARVIS_TEST_POS", 12.5) == 30.0
    for bad in ("oops", "-3", "0"):
        monkeypatch.setenv("JARVIS_TEST_POS", bad)
        assert env_positive_float("JARVIS_TEST_POS", 12.5) == 12.5

    monkeypatch.setenv(temp_sweep.MIN_AGE_ENV, "oops")
    assert temp_sweep.min_age_seconds() == temp_sweep.DEFAULT_MIN_AGE_SECONDS
    monkeypatch.setenv(temp_sweep.EVIDENCE_MIN_AGE_ENV, "60")
    assert temp_sweep.evidence_min_age_seconds() == 60.0
    monkeypatch.setenv(_queue_paths._ORPHAN_STAGING_ENV, "-1")
    assert _queue_paths._orphan_min_age_seconds() == \
        _queue_paths.ORPHAN_STAGING_MIN_AGE_SECONDS
    monkeypatch.setenv(temp_sweep.EVIDENCE_SWEEP_ENV, "off")
    assert temp_sweep.evidence_sweep_enabled() is False
    monkeypatch.delenv(temp_sweep.EVIDENCE_SWEEP_ENV, raising=False)
    assert temp_sweep.evidence_sweep_enabled() is True


# ---------------------------------------------------------- sqlite close
def test_sqlite_close_mixin_reused(tmp_path):
    from src.common.sqlite_store import SqliteCloseMixin
    from src.intel.store import IntelStore
    from src.kernels.memory.store import MemoryStore

    for cls in (IntelStore, MemoryStore):
        assert issubclass(cls, SqliteCloseMixin), cls
        assert cls.close is SqliteCloseMixin.close, cls
    intel = IntelStore(str(tmp_path / "intel.db"))
    intel.close()
    intel.close()
    memory = MemoryStore(str(tmp_path / "memory.db"))
    memory.close()
    memory.close()


# ---------------------------------------------------------- avatar safe emit
def test_avatar_safe_emit_single_authority(monkeypatch):
    import src.avatar_state_adapters as adapters
    from src.common.state_audit import emit_avatar_event_safe

    seen = []
    monkeypatch.setattr(
        adapters, "emit_runtime_event",
        lambda agent_id, event_type, session_id=None, payload=None:
        seen.append((agent_id, event_type, session_id, payload)) or True)
    emit_avatar_event_safe("bot1", "task.started", {"k": 1}, session_id="s1")
    assert seen == [("bot1", "task.started", "s1", {"k": 1})]

    def boom(*args, **kwargs):
        raise RuntimeError("engine down")

    monkeypatch.setattr(adapters, "emit_runtime_event", boom)
    emit_avatar_event_safe("bot1", "task.started")

    for rel in ("src/ai/team_service.py", "src/permission_center/service.py",
                "src/ai/jarvis.py"):
        source = (ROOT / rel).read_text(encoding="utf-8")
        assert "emit_avatar_event_safe" in source, rel
        assert "from src.avatar_state_adapters import emit_runtime_event" \
            not in source, rel


# ---------------------------------------------------------- feedback find_by
def test_feedback_find_by_single_path():
    from src.feedback.feedback_model import Feedback
    from src.feedback.feedback_repository import FeedbackRepository

    assert hasattr(FeedbackRepository, "_find_by")
    repo = FeedbackRepository()
    repo.save(Feedback(task_id="t1", workflow_id="w1", agent_id="a1"))
    repo.save(Feedback(task_id="t2", workflow_id="w1", agent_id="a2"))
    assert [f.task_id for f in repo.find_by_task_id("t1")] == ["t1"]
    assert len(repo.find_by_workflow_id("w1")) == 2
    assert [f.task_id for f in repo.find_by_agent_id("a2")] == ["t2"]
    assert repo.find_by_task_id("nope") == []


# ---------------------------------------------------------- dead imports
def test_dead_imports_removed():
    checks = {
        "src/ai/opportunity_radar.py": "import asyncio",
        # rate_counting 的 import time 已被惰性修剪（prune_expired）真用，
        # 不再是 dead import（2026-12-22 CI K-A 实证 time.monotonic 两处）。
        "src/gateway/be_suggest_c.py": "import time",
    }
    for rel, needle in checks.items():
        lines = (ROOT / rel).read_text(encoding="utf-8").splitlines()
        assert needle not in [line.strip() for line in lines], rel
    privacy = (ROOT / "src/common/screen_privacy.py").read_text(encoding="utf-8")
    assert "dataclass, field" not in privacy
    assert "Optional" not in privacy.split("PHONE_PLACEHOLDER")[0]
