"""backend-five20 分片 B：死码重复面收敛等价与负测。

十查（动态/反射/配置/插件/事件/路由/迁移/外部/Worker/构建）：
公开名全部保留（disconnect/test_connection/_require_agent/reload/
on_dead_letter/data_dir/stats/as_dict/breach window/model get/list/
breaker state），只删重复实现体，判定收单权威。
刻意分离：dual_engine supervisor/envelope（绑模块全局/路由/错误
契约，历批登记）、integrations _default_center 懒导入与
_require_enabled（绑各自异常/文案）、kernel 全局 manager 单例
（_registry 私有读 + 测试 _global_manager 复位缝）、safe_math
反射、local_handlers globals 动态注册、sandbox cleanup 抽象
（强制显式回收，five18 登记）、Space/账号判定面（分片 A）、
orphan 登记面（分片 C）、compliance 各框架字段面、cli backup
默认目录（落点不同）、identity _persistence 默认目录
（app_data_dir 口径不同）、ToolExecutor.stats（非 pipeline 域）。
"""
from __future__ import annotations

import pytest


def _cfg(name="x"):
    from src.integrations.base_adapter import AuthType, IntegrationConfig

    return IntegrationConfig(
        name=name, auth_type=AuthType.API_KEY, api_key="<redacted>",
        base_url="")  # empty reads the official default host


ADAPTER_MODULES = [
    "airtable", "asana", "box", "brevo", "clickup", "confluence",
    "discord", "dropbox", "figma", "github", "gitlab", "google_sheets",
    "hubspot", "jira", "linear", "medium", "meta_social", "monday",
    "notion", "pagerduty", "salesforce", "shopify", "slack", "stripe",
    "trello", "wordpress", "zendesk",
]


def _adapter_classes():
    import importlib

    from src.integrations.base_adapter import BaseIntegrationAdapter

    classes = []
    for name in ADAPTER_MODULES:
        mod = importlib.import_module(f"src.integrations.{name}_adapter")
        for obj in vars(mod).values():
            if (isinstance(obj, type)
                    and issubclass(obj, BaseIntegrationAdapter)
                    and obj is not BaseIntegrationAdapter
                    and obj.__module__ == mod.__name__):
                classes.append(obj)
    return classes


# ------------------------------------------------------- adapter disconnect
def test_adapter_disconnect_single_authority():
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter, ConnectionStatus)

    classes = _adapter_classes()
    assert len(classes) == 27
    for cls in classes:
        assert "disconnect" not in cls.__dict__, cls
        assert cls.disconnect is BaseIntegrationAdapter.disconnect, cls

    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.google_sheets_adapter import GoogleSheetsAdapter
    from src.integrations.meta_social_adapter import MetaSocialAdapter
    from src.integrations.stripe_adapter import StripeAdapter

    air = AirtableAdapter(_cfg("airtable"))
    air._status = ConnectionStatus.CONNECTED
    air._user_id = "u1"
    air._cached_bases = {"b": 1}
    air._webhooks = [1]
    assert air.disconnect() is True
    assert air._status is ConnectionStatus.DISCONNECTED
    assert air._user_id is None and air._cached_bases == {}
    assert air._webhooks == [] and air._session is None
    # 重置的容器是新对象，不与类级声明共享
    air._cached_bases["x"] = 1
    assert AirtableAdapter(_cfg("airtable"))._cached_bases == {}

    stripe = StripeAdapter(_cfg("stripe"))
    stripe._livemode = True
    assert stripe.disconnect() is True and stripe._livemode is False

    sheets = GoogleSheetsAdapter(_cfg("google_sheets"))
    sheets._status = ConnectionStatus.CONNECTED
    assert sheets.disconnect() is True
    assert sheets._status is ConnectionStatus.DISCONNECTED

    meta = MetaSocialAdapter(_cfg("meta_social"))
    meta._vault_cache = {"k": 1}
    assert meta.disconnect() is True and meta._vault_cache is None


# --------------------------------------------------- adapter test_connection
def test_adapter_test_connection_single_authority():
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter, ConnectionStatus)

    for cls in _adapter_classes():
        assert "test_connection" not in cls.__dict__, cls
        assert cls.test_connection is BaseIntegrationAdapter.test_connection, cls

    def connected(cls, name):
        obj = cls(_cfg(name))
        obj._status = ConnectionStatus.CONNECTED
        return obj

    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.asana_adapter import AsanaAdapter
    from src.integrations.discord_adapter import DiscordAdapter
    from src.integrations.google_sheets_adapter import GoogleSheetsAdapter
    from src.integrations.hubspot_adapter import HubSpotAdapter
    from src.integrations.linear_adapter import LinearAdapter
    from src.integrations.slack_adapter import SlackAdapter

    air = connected(AirtableAdapter, "airtable")
    calls = []
    air._api_call = lambda *a, **k: calls.append((a, k)) or {"id": "1"}
    assert air.test_connection() is True
    assert calls == [(("meta/whoami",), {})]
    air._status = ConnectionStatus.DISCONNECTED
    assert air.test_connection() is False and len(calls) == 1

    disc = connected(DiscordAdapter, "discord")
    disc._api_call = lambda *a, **k: {"id": "1"} if a == ("GET", "users/@me") else {}
    assert disc.test_connection() is True

    asana = connected(AsanaAdapter, "asana")
    asana._api_call = lambda *a, **k: {"data": {"gid": "1"}}
    assert asana.test_connection() is True
    asana._api_call = lambda *a, **k: {"gid": "1"}
    assert asana.test_connection() is False

    hub = connected(HubSpotAdapter, "hubspot")
    seen = {}
    hub._api_call = lambda *a, **k: seen.update(a=a, k=k) or {"results": []}
    assert hub.test_connection() is True
    assert seen == {"a": ("GET", "crm/v3/objects/contacts"),
                    "k": {"params": {"limit": 1}}}

    lin = connected(LinearAdapter, "linear")
    lin._graphql = lambda q: {"data": {"viewer": {"id": "1"}}}
    assert lin.test_connection() is True

    slack = connected(SlackAdapter, "slack")
    slack._api_call = lambda *a, **k: {"ok": False}
    assert slack.test_connection() is False
    slack._api_call = lambda *a, **k: {"ok": True}
    assert slack.test_connection() is True

    sheets = GoogleSheetsAdapter(_cfg("google_sheets"))
    sheets._token = lambda: "tok"
    assert sheets.test_connection() is True

    def boom():
        raise RuntimeError("no token")

    sheets._token = boom
    assert sheets.test_connection() is False


# ---------------------------------------------------------- close context
def test_close_context_mixin_single_authority(tmp_path):
    from src.api.providers_metrics import ProviderMetricsRepository
    from src.artifacts.index import ArtifactIndex
    from src.common.close_context import CloseContextMixin
    from src.computer.terminal.vault_provider import VaultSecretLease
    from src.intel.http_base import BudgetedHttpClient
    from src.kernels.execution._journal import ExecutionJournal
    from src.model_hub.store import ModelHubStore

    for cls in (ProviderMetricsRepository, ArtifactIndex,
                BudgetedHttpClient, ModelHubStore, VaultSecretLease,
                ExecutionJournal):
        assert issubclass(cls, CloseContextMixin), cls
        assert cls.__enter__ is CloseContextMixin.__enter__, cls
        assert cls.__exit__ is CloseContextMixin.__exit__, cls

    with BudgetedHttpClient(base_url="https://example.invalid") as client:
        assert client.network_enabled is False
    with ArtifactIndex(str(tmp_path / "idx.db")) as index:
        assert index is not None


def test_sqlite_close_mixin_artifact_and_journal(tmp_path):
    from src.artifacts.index import ArtifactIndex
    from src.common.sqlite_store import SqliteCloseMixin
    from src.kernels.execution._journal import ExecutionJournal

    for cls in (ArtifactIndex, ExecutionJournal):
        assert issubclass(cls, SqliteCloseMixin), cls
        assert cls.close is SqliteCloseMixin.close, cls

    index = ArtifactIndex(str(tmp_path / "idx.db"))
    index.close()
    index.close()  # 幂等
    assert index._conn is None
    journal = ExecutionJournal(str(tmp_path / "journal.db"))
    journal.close()
    journal.close()
    assert journal._conn is None


# ------------------------------------------------------------ require agent
def test_require_agent_mixin_single_authority():
    from src.common.require_agent import RequireAgentMixin
    from src.model_hub.service import ModelHubService
    from src.model_hub.service import NotFoundError as HubNotFound
    from src.permission_center.service import PermissionNotFoundError as PcNotFound
    from src.permission_center.service import PermissionCenterService

    for cls, err in ((ModelHubService, HubNotFound),
                     (PermissionCenterService, PcNotFound)):
        assert issubclass(cls, RequireAgentMixin), cls
        assert cls._require_agent is RequireAgentMixin._require_agent, cls
        svc = object.__new__(cls)
        svc._agent_exists = lambda agent_id: agent_id == "bot-ok"
        assert svc._require_agent(" bot-ok ") == "bot-ok"
        with pytest.raises(err) as caught:
            svc._require_agent("bot-missing")
        assert caught.value.code == "agent_not_found"


# ----------------------------------------------------------- reloadable cache
def test_reloadable_cache_single_authority(monkeypatch):
    from src.ai.host_command import confirm, enablement
    from src.common.singleton import ReloadableCache
    from src.kernels import _enforcement

    for mod in (_enforcement, enablement, confirm):
        assert isinstance(mod._cache, ReloadableCache), mod
        assert mod.reload.__self__ is mod._cache, mod

    cache = ReloadableCache()
    calls = []
    assert cache.get("k", lambda: calls.append(1) or 7) == 7
    assert cache.get("k", lambda: calls.append(1) or 9) == 7
    assert cache.get("k2", lambda: 9) == 9
    cache.reload()
    assert cache.get("k", lambda: 11) == 11
    cache.set(13)
    assert cache.get(None, lambda: 17) == 13

    monkeypatch.setenv(enablement.ENV_VAR, "on")
    enablement.reload()
    assert enablement.is_enabled() is True
    monkeypatch.setenv(enablement.ENV_VAR, "off")
    enablement.reload()
    # full_authority 可能为真时不强断言 False，只断言与直算一致
    assert enablement.is_enabled() == (
        enablement.parse_enablement("off") or enablement.full_authority())

    monkeypatch.delenv(confirm.ENV_VAR, raising=False)
    confirm.reload()
    confirm._cache.set(False)
    assert confirm.is_confirmation_enabled() is False
    confirm.reload()


# ------------------------------------------------------------- dead letter
def test_dead_letter_hooks_mixin_single_authority():
    from src.common.dead_letter import DeadLetterHook, DeadLetterHooksMixin
    from src.tasks.local_scheduler import DeadLetterHook as SchedulerHook
    from src.tasks.local_scheduler import LocalScheduler
    from src.workers.process_supervisor import DeadLetterHook as SupervisorHook
    from src.workers.process_supervisor import ProcessSupervisor

    assert SchedulerHook is DeadLetterHook
    assert SupervisorHook is DeadLetterHook
    for cls in (LocalScheduler, ProcessSupervisor):
        assert issubclass(cls, DeadLetterHooksMixin), cls
        assert cls.on_dead_letter is DeadLetterHooksMixin.on_dead_letter, cls
        obj = object.__new__(cls)
        obj._dead_letter_hooks = []
        hook = lambda payload: None  # noqa: E731
        obj.on_dead_letter(hook)
        assert obj._dead_letter_hooks == [hook]
        with pytest.raises(ValueError):
            obj.on_dead_letter("not-callable")


# ---------------------------------------------------------------- data dir
def test_data_dir_alias_identity():
    from src.common.engines import data_dir
    from src.common.env_compat import platform_data_dir
    from src.common.integrity_key import default_data_dir

    assert data_dir is platform_data_dir
    assert default_data_dir is platform_data_dir


# ------------------------------------------------------------ pipeline stats
def test_pipeline_stats_single_authority():
    from src.pipelines.base import PipelineStage
    from src.pipelines.sinks import BaseSink, MemorySink
    from src.pipelines.sources import BaseSource, MemorySource
    from src.pipelines.transforms import BaseTransform, FilterTransform

    for cls in (BaseSink, BaseSource, BaseTransform):
        assert "stats" not in cls.__dict__, cls
    assert PipelineStage.stats.fget is not None
    sink = MemorySink()
    assert sink.stats is sink._stats
    source = MemorySource(data=[{"a": 1}])
    assert source.stats is source._stats
    transform = FilterTransform(lambda r: True)
    assert transform.stats is transform._stats


# ------------------------------------------------------------------ as_dict
def test_as_dict_mixin_single_authority():
    from src.ai.deep_research import DeepResearchReport
    from src.ai.web_research import SourceItem
    from src.common.as_dict import AsDictMixin
    from src.tasks.reminder_notify import NotifyResult

    for cls in (DeepResearchReport, SourceItem, NotifyResult):
        assert issubclass(cls, AsDictMixin), cls
        assert cls.as_dict is AsDictMixin.as_dict, cls
    assert NotifyResult(channel="c", ok=True, detail="d").as_dict() == {
        "channel": "c", "ok": True, "detail": "d"}
    item = SourceItem(title="t", url="https://example.invalid", site="s")
    assert item.as_dict()["title"] == "t"


# ------------------------------------------------------------ breach window
def test_breach_deadline_window_single_authority():
    from src.compliance.breach import (
        BreachDeadlineMixin, BreachWindowMixin)
    from src.compliance.gdpr import (
        BreachStatus, DataBreachManager, DataBreachRecord)
    from src.compliance.hipaa import (
        BreachClassification, HipaaBreachManager, HipaaBreachRecord)

    for cls in (DataBreachRecord, HipaaBreachRecord):
        assert issubclass(cls, BreachDeadlineMixin), cls
        assert cls.__post_init__ is BreachDeadlineMixin.__post_init__, cls
    for cls in (DataBreachManager, HipaaBreachManager):
        assert issubclass(cls, BreachWindowMixin), cls

    gdpr = DataBreachRecord(
        breach_id="g1", detected_at=1000.0, status=BreachStatus.DETECTED)
    assert gdpr.notification_deadline == 1000.0 + 72 * 3600
    hipaa = HipaaBreachRecord(
        breach_id="h1", detected_at=1000.0,
        classification=BreachClassification.BREACH)
    assert hipaa.notification_deadline == 1000.0 + 60 * 24 * 3600
    explicit = DataBreachRecord(
        breach_id="g2", detected_at=1000.0, status=BreachStatus.DETECTED,
        notification_deadline=123.0)
    assert explicit.notification_deadline == 123.0

    gm = DataBreachManager()
    gm._breaches["g1"] = gdpr
    assert gm.is_within_72h_window("missing") is False
    assert gm.is_within_72h_window("g1") is False  # deadline 已过
    hm = HipaaBreachManager()
    hm._breaches["h1"] = hipaa
    assert hm.is_within_60day_window("missing") is False


# --------------------------------------------------------------- model dict
def test_model_dict_mixin_single_authority():
    from src.model_gateway.model_registry_extended import (
        ModelDictMixin, ModelRegistryExtended, RegisteredModelExtended)
    from src.model_gateway.router import SmartRouter

    for cls in (ModelRegistryExtended, SmartRouter):
        assert issubclass(cls, ModelDictMixin), cls
    assert ModelRegistryExtended.get is ModelDictMixin.get
    assert ModelRegistryExtended.list_all is ModelDictMixin.list_all
    assert SmartRouter.get_model is ModelDictMixin.get
    assert SmartRouter.list_models is ModelDictMixin.list_all

    router = SmartRouter()
    model = RegisteredModelExtended(model_id="m1", model_name="M1", provider="p")
    router.add_model(model)
    assert router.get_model("m1") is model
    assert router.list_models() == [model]
    assert router.get_model("missing") is None


# ------------------------------------------------------------ breaker shell
def test_breaker_shell_mixin_single_authority():
    from src.common.circuit_breaking import BreakerShellMixin
    from src.model_gateway.load_balancer import (
        EndpointCircuitBreakerState as LbState, EndpointCircuitBreaker)
    from src.model_gateway.router import (
        ModelCircuitBreaker, ModelCircuitBreakerState as RouterState)

    for cls in (EndpointCircuitBreaker, ModelCircuitBreaker):
        assert issubclass(cls, BreakerShellMixin), cls
        assert cls.state.fget is BreakerShellMixin.state.fget, cls
        assert cls.failure_count.fget is BreakerShellMixin.failure_count.fget, cls
        assert cls.success_count.fget is BreakerShellMixin.success_count.fget, cls

    breaker = ModelCircuitBreaker(model_id="m1", failure_threshold=2)
    assert breaker.state is RouterState.CLOSED
    breaker.state = RouterState.OPEN
    assert breaker.state is RouterState.OPEN
    breaker.state = RouterState.CLOSED
    assert breaker.state is RouterState.CLOSED
    assert breaker.failure_count == 0
    breaker.failure_count = 5  # 非清零赋值保留为无操作
    assert breaker.failure_count == 0
    breaker.success_count = 3
    assert breaker.success_count == 0

    endpoint = EndpointCircuitBreaker("e1")
    endpoint.half_open_requests = 2
    endpoint.state = LbState.CLOSED
    assert endpoint.half_open_requests == 0
    assert endpoint.state is LbState.CLOSED
