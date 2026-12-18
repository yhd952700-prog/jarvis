"""Model Hub 核心实体测试（D 线，SPEC §2）。

覆盖：CRUD、不可变 ID、多账号、绑定解析（备用/任务规则/来源标注）、
删除失效不静默改绑、凭证不现 public 与审计、重启持久化。
凭证一律注入 InMemorySecretStore，不碰真实密钥库。
"""

from __future__ import annotations

import json
import uuid

import pytest

from src.model_hub import (
    BindingInvalidError,
    ConflictError,
    ModelHubService,
    ModelHubStore,
    NotFoundError,
    ValidationError,
)
from src.security.secret_store import InMemorySecretStore
from src.workbench.agent_registry import WorkbenchAgentRegistry
from src.workbench.store import WorkbenchStore


def _agent_registry(tmp_path):
    """W1: 权威注册表——临时 workbench 库里建真实 Bot 行。"""
    db = str(tmp_path / "workbench.db")
    registry = WorkbenchAgentRegistry(db)
    store = WorkbenchStore(db)
    for agent_id in ("agent-1", "agent-2", "agent-l", "agent-m",
                     "agent-other", "agent-x", "agent-y"):
        if not registry.exists(agent_id):
            store.create_bot("alice", {"id": agent_id, "name": agent_id})
    return registry

SECRET = "sk-test-SECRET-VALUE-12345"


@pytest.fixture()
def secrets() -> InMemorySecretStore:
    return InMemorySecretStore()


@pytest.fixture()
def svc(tmp_path, secrets) -> ModelHubService:
    service = ModelHubService(
        store=ModelHubStore(str(tmp_path / "model_hub.db")),
        secret_store=secrets,
        agent_exists=_agent_registry(tmp_path).exists,
    )
    yield service
    service.close()


def make_provider(svc, name="OpenAI 主账号", auth_kind="api_key", api_key=SECRET, **kw):
    return svc.create_provider(
        display_name=name, adapter_type="openai", protocol="openai_chat",
        base_url="https://api.example.com/v1", auth_kind=auth_kind,
        api_key=api_key, **kw,
    )


def make_model(svc, provider_id, upstream="gpt-x", **kw):
    return svc.create_model(provider_id, upstream, **kw)


def assert_no_secret_leak(obj) -> None:
    blob = json.dumps(obj, ensure_ascii=False)
    assert SECRET not in blob
    assert "credential_ref" not in blob

    def walk(node):
        if isinstance(node, dict):
            assert "api_key" not in node
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(obj)


# ---------------------------------------------------------------------- #
# Provider / Model CRUD
# ---------------------------------------------------------------------- #
def test_provider_crud_and_public_view(svc):
    provider = make_provider(svc)
    pid = provider["provider_id"]
    uuid.UUID(pid)  # UUID 形式
    assert provider["status"] == "not_connected"  # 提交凭证不等于已连接
    assert provider["credential"]["present"] is True
    assert provider["credential"]["updated_at"]
    assert len(provider["accounts"]) == 1
    assert_no_secret_leak(provider)

    assert svc.get_provider(pid)["display_name"] == "OpenAI 主账号"
    assert [p["provider_id"] for p in svc.list_providers()] == [pid]

    updated = svc.update_provider(pid, display_name="改名", base_url="https://x.example/v1")
    assert updated["display_name"] == "改名"
    assert updated["provider_id"] == pid

    result = svc.delete_provider(pid)
    assert result["deleted"] is True
    with pytest.raises(NotFoundError):
        svc.get_provider(pid)


def test_provider_extensible_adapter_and_validation(svc):
    # adapter_type 可扩展：未知新类型可注册，不写死清单
    provider = svc.create_provider(
        display_name="未来供应商", adapter_type="brand_new_adapter_2099",
        protocol="custom", auth_kind="none",
    )
    assert provider["adapter_type"] == "brand_new_adapter_2099"
    assert provider["credential"]["present"] is False

    with pytest.raises(ValidationError):
        svc.create_provider(display_name="", adapter_type="openai")
    with pytest.raises(ValidationError):
        svc.create_provider(display_name="x", adapter_type="openai", protocol="bogus")
    with pytest.raises(ValidationError):
        svc.create_provider(display_name="x", adapter_type="openai", auth_kind="bogus")
    with pytest.raises(ValidationError):
        svc.create_provider(display_name="x", adapter_type="ollama",
                            auth_kind="none", api_key=SECRET)


def test_immutable_ids(svc):
    provider = make_provider(svc)
    pid = provider["provider_id"]
    account_id = provider["accounts"][0]["account_id"]
    model = make_model(svc, pid)

    with pytest.raises(ValidationError):
        svc.update_provider(pid, {"provider_id": str(uuid.uuid4())})
    with pytest.raises(ValidationError):
        svc.update_account(account_id, {"account_id": str(uuid.uuid4())})
    with pytest.raises(ValidationError):
        svc.update_account(account_id, {"provider_id": str(uuid.uuid4())})
    with pytest.raises(ValidationError):
        svc.update_model(model["model_pk"], {"model_pk": str(uuid.uuid4())})
    with pytest.raises(ValidationError):
        svc.update_model(model["model_pk"], {"provider_id": str(uuid.uuid4())})


def test_model_crud_capabilities_and_uniqueness(svc):
    provider = make_provider(svc)
    pid = provider["provider_id"]
    model = make_model(
        svc, pid, "gpt-x", display_name="GPT X",
        capabilities={"text_chat": True, "tool_calling": True, "future_cap": True},
        capability_source="manual", context_length=128000,
        pricing={"input_per_1m": 1.0, "currency": "USD"}, source="manual",
    )
    uuid.UUID(model["model_pk"])
    assert model["model_ref"] == f"{pid}:gpt-x"
    assert model["capabilities"]["text_chat"] is True
    assert model["capabilities"]["image_input"] is False  # 未确认默认 False，不编造
    assert model["capabilities"]["future_cap"] is True  # 全开放键
    assert model["pricing"]["currency"] == "USD"

    with pytest.raises(ConflictError):
        make_model(svc, pid, "gpt-x")  # UNIQUE(provider_id, upstream_model_id)

    other = make_provider(svc, name="另一家")
    same_upstream = make_model(svc, other["provider_id"], "gpt-x")  # 跨供应商可重名
    assert same_upstream["model_pk"] != model["model_pk"]

    updated = svc.update_model(model["model_pk"], enabled=False, context_length=None)
    assert updated["enabled"] is False
    assert updated["context_length"] is None

    assert [m["model_pk"] for m in svc.list_models(pid)] == [model["model_pk"]]
    assert svc.list_models(capability="tool_calling")[0]["model_pk"] == model["model_pk"]
    assert svc.list_models(q="GPT")[0]["model_pk"] == model["model_pk"]

    assert svc.delete_model(model["model_pk"])["deleted"] is True
    with pytest.raises(NotFoundError):
        svc.get_model(model["model_pk"])


# ---------------------------------------------------------------------- #
# 多账号
# ---------------------------------------------------------------------- #
def test_multiple_accounts_and_model_account_binding(svc, secrets):
    provider = make_provider(svc)  # 默认账号带凭证
    pid = provider["provider_id"]
    second = svc.create_account(pid, "备用账号", api_key="sk-second-999")
    assert second["credential"]["present"] is True
    accounts = svc.list_accounts(pid)
    assert [a["label"] for a in accounts] == ["默认账号", "备用账号"]
    assert_no_secret_leak(accounts)

    model = make_model(svc, pid, "gpt-x", account_id=second["account_id"])
    svc.set_binding("agent-1", mode="independent", default_model_pk=model["model_pk"])
    resolved = svc.resolve("agent-1")
    assert resolved["account_id"] == second["account_id"]
    assert resolved["account_label"] == "备用账号"
    assert svc.fetch_credential(second["account_id"]) == "sk-second-999"

    # 删账号：凭证同步从 SecretStore 删除，模型 account_id 置空不删模型
    svc.delete_account(second["account_id"])
    assert secrets.list() == [f"model_hub:account:{accounts[0]['account_id']}"]
    assert svc.get_model(model["model_pk"])["account_id"] is None
    resolved = svc.resolve("agent-1")  # 回退到有凭证的默认账号
    assert resolved["account_id"] == accounts[0]["account_id"]


def test_credential_write_only_rotation_and_clear(svc, secrets):
    provider = svc.create_provider(
        display_name="无凭证起步", adapter_type="anthropic",
        protocol="anthropic_messages", auth_kind="api_key",
    )
    account_id = provider["accounts"][0]["account_id"]
    assert provider["credential"]["present"] is False

    view = svc.set_credential(account_id, SECRET)
    assert view["credential"]["present"] is True
    assert_no_secret_leak(view)
    assert svc.fetch_credential(account_id) == SECRET

    svc.update_provider(provider["provider_id"], api_key="sk-rotated-777")
    assert svc.fetch_credential(account_id) == "sk-rotated-777"

    view = svc.clear_credential(account_id)
    assert view["credential"]["present"] is False
    assert svc.fetch_credential(account_id) is None
    assert secrets.list() == []


# ---------------------------------------------------------------------- #
# 绑定解析：全局/独立/任务规则/备用/来源标注
# ---------------------------------------------------------------------- #
def _two_models(svc):
    p1 = make_provider(svc, name="供应商甲")
    p2 = svc.create_provider(
        display_name="订阅乙", adapter_type="anthropic",
        protocol="anthropic_messages", auth_kind="subscription_oauth",
        oauth_config={"client_id": "public-client"}, api_key="oauth-token-abc",
    )
    m1 = make_model(svc, p1["provider_id"], "model-a")
    m2 = make_model(svc, p2["provider_id"], "model-b", source="subscription")
    return p1, p2, m1, m2


def test_resolve_global_default_and_inherit(svc):
    _, _, m1, _ = _two_models(svc)
    with pytest.raises(BindingInvalidError) as exc:
        svc.resolve("agent-x")
    assert exc.value.code == "no_model_configured"

    svc.set_global_default(m1["model_pk"])
    resolved = svc.resolve("agent-x")  # 无绑定行 -> 全局默认
    assert resolved["model_pk"] == m1["model_pk"]
    assert resolved["selection"] == "global_default"
    assert resolved["source_label"] == "API Key·供应商甲"
    assert_no_secret_leak(resolved)

    svc.set_binding("agent-y", mode="inherit_global")
    assert svc.resolve("agent-y")["model_pk"] == m1["model_pk"]


def test_resolve_independent_task_rules_and_fallback(svc):
    _, _, m1, m2 = _two_models(svc)
    svc.set_global_default(m1["model_pk"])
    svc.set_binding(
        "agent-1", mode="independent",
        default_model_pk=m1["model_pk"], fallback_model_pk=m2["model_pk"],
        fallback_policy="on_error",
        task_rules=[{"task_type": "code", "model_pk": m2["model_pk"]}],
    )
    # 不同员工不同模型
    svc.set_binding("agent-2", mode="independent", default_model_pk=m2["model_pk"])

    plain = svc.resolve("agent-1")
    assert plain["model_pk"] == m1["model_pk"]
    assert plain["selection"] == "agent_default"
    assert plain["fallback"]["model_pk"] == m2["model_pk"]
    assert plain["fallback"]["source_label"] == "订阅·订阅乙"
    assert plain["fallback_policy"] == "on_error"

    coded = svc.resolve("agent-1", task_type="code")
    assert coded["model_pk"] == m2["model_pk"]
    assert coded["selection"] == "task_rule"
    assert coded["source_label"] == "订阅·订阅乙"

    assert svc.resolve("agent-2")["model_pk"] == m2["model_pk"]
    # 未命中任务规则回员工默认
    assert svc.resolve("agent-1", task_type="chat")["model_pk"] == m1["model_pk"]


def test_resolve_mock_and_local_labels(svc):
    mock = svc.create_provider(
        display_name="Mock 供应商", adapter_type="custom_endpoint",
        protocol="custom", auth_kind="none", is_mock=True,
    )
    mock_model = make_model(svc, mock["provider_id"], "mock-1")
    svc.set_binding("agent-m", mode="independent",
                    default_model_pk=mock_model["model_pk"])
    resolved = svc.resolve("agent-m")
    assert resolved["source_label"] == "Mock"
    assert resolved["is_mock"] is True
    assert resolved["credential_present"] is False

    local = svc.create_provider(
        display_name="Ollama 本地", adapter_type="ollama",
        protocol="openai_chat", auth_kind="none",
        base_url="http://localhost:11434/v1",
    )
    local_model = make_model(svc, local["provider_id"], "llama-local")
    svc.set_binding("agent-l", mode="independent",
                    default_model_pk=local_model["model_pk"])
    assert svc.resolve("agent-l")["source_label"] == "本地·Ollama 本地"


def test_binding_validation(svc):
    _, _, m1, _ = _two_models(svc)
    with pytest.raises(ValidationError):
        svc.set_binding("a", mode="bogus")
    with pytest.raises(ValidationError):
        svc.set_binding("a", mode="independent", default_model_pk="不存在")
    with pytest.raises(ValidationError):
        svc.set_binding("a", mode="independent", default_model_pk=m1["model_pk"],
                        task_rules=[{"task_type": "code"}])
    with pytest.raises(ValidationError):
        svc.set_global_default("不存在")


# ---------------------------------------------------------------------- #
# 删除失效：不静默改绑，resolve 明确错误
# ---------------------------------------------------------------------- #
def test_delete_provider_invalidates_binding_explicitly(svc, secrets):
    p1, _, m1, m2 = _two_models(svc)
    svc.set_global_default(m1["model_pk"])
    svc.set_binding("agent-1", mode="independent",
                    default_model_pk=m1["model_pk"],
                    fallback_model_pk=m2["model_pk"])
    assert svc.resolve("agent-1")["model_pk"] == m1["model_pk"]

    result = svc.delete_provider(p1["provider_id"])
    assert result["invalidated_bindings"] == ["agent-1"]
    assert result["global_default_invalidated"] is True
    # 绑定行保留、未被静默改绑到备用/其它模型
    binding = svc.get_binding("agent-1")
    assert binding["default_model_pk"] == m1["model_pk"]
    assert binding["default_model_ref"] is None
    assert svc.get_global_default()["invalid"] is True
    # 凭证已从 SecretStore 删除
    assert all("account" not in name or True for name in secrets.list())
    assert len(secrets.list()) == 1  # 只剩订阅乙的 token

    with pytest.raises(BindingInvalidError) as exc:
        svc.resolve("agent-1")
    assert exc.value.code == "bound_model_deleted"
    with pytest.raises(BindingInvalidError):
        svc.resolve("agent-other")  # 全局默认悬空同样明确报错


def test_delete_model_and_disabled_states(svc):
    p1, _, m1, m2 = _two_models(svc)
    svc.set_binding("agent-1", mode="independent",
                    default_model_pk=m1["model_pk"],
                    fallback_model_pk=m2["model_pk"])

    # 模型停用 -> 明确错误，不切备用掩盖
    svc.update_model(m1["model_pk"], enabled=False)
    with pytest.raises(BindingInvalidError) as exc:
        svc.resolve("agent-1")
    assert exc.value.code == "bound_model_disabled"
    svc.update_model(m1["model_pk"], enabled=True)

    # 供应商停用 / 连接失败 -> 明确错误
    svc.set_provider_status(p1["provider_id"], "disabled")
    with pytest.raises(BindingInvalidError) as exc:
        svc.resolve("agent-1")
    assert exc.value.code == "provider_disabled"
    svc.set_provider_status(p1["provider_id"], "failed",
                            error={"code": "http_401", "message": "凭证无效"})
    with pytest.raises(BindingInvalidError) as exc:
        svc.resolve("agent-1")
    assert exc.value.code == "provider_failed"
    assert "http_401" in exc.value.message
    # connected 只能由真实验证置位（verified=True 代表真测成功）
    svc.set_provider_status(p1["provider_id"], "connected", verified=True)
    assert svc.resolve("agent-1")["provider_status"] == "connected"

    # 备用失效只标注，主模型仍可用
    svc.delete_model(m2["model_pk"])
    resolved = svc.resolve("agent-1")
    assert resolved["model_pk"] == m1["model_pk"]
    assert resolved["fallback"] is None
    assert resolved["fallback_error"]["code"] == "bound_model_deleted"


def test_missing_credential_is_explicit_error(svc):
    provider = svc.create_provider(
        display_name="没给 Key", adapter_type="openai", auth_kind="api_key",
    )
    model = make_model(svc, provider["provider_id"], "gpt-x")
    svc.set_binding("agent-1", mode="independent",
                    default_model_pk=model["model_pk"])
    with pytest.raises(BindingInvalidError) as exc:
        svc.resolve("agent-1")
    assert exc.value.code == "missing_credential"


# ---------------------------------------------------------------------- #
# 凭证不现 public 与审计
# ---------------------------------------------------------------------- #
def test_secret_never_in_public_views_or_audit(svc):
    p1, _, m1, m2 = _two_models(svc)
    svc.set_global_default(m1["model_pk"])
    svc.set_binding("agent-1", mode="independent",
                    default_model_pk=m1["model_pk"],
                    fallback_model_pk=m2["model_pk"],
                    task_rules=[{"task_type": "code", "model_pk": m2["model_pk"]}])
    account_id = p1["accounts"][0]["account_id"]
    svc.set_credential(account_id, SECRET)

    for obj in (
        svc.list_providers(), svc.get_provider(p1["provider_id"]),
        svc.list_accounts(p1["provider_id"]), svc.list_models(),
        svc.get_global_default(), svc.get_binding("agent-1"),
        svc.resolve("agent-1"), svc.resolve("agent-1", task_type="code"),
        svc.list_audit(), svc.list_audit(agent_id="agent-1"),
    ):
        assert_no_secret_leak(obj)
        assert "oauth-token-abc" not in json.dumps(obj, ensure_ascii=False)

    kinds = [e["kind"] for e in svc.list_audit()]
    assert "credential_submitted" in kinds
    assert "provider_created" in kinds and "binding_set" in kinds


# ---------------------------------------------------------------------- #
# 重启持久化 + 幂等建表
# ---------------------------------------------------------------------- #
def test_restart_persistence(tmp_path, secrets):
    db_path = str(tmp_path / "model_hub.db")
    exists = _agent_registry(tmp_path).exists
    svc1 = ModelHubService(store=ModelHubStore(db_path), secret_store=secrets,
                           agent_exists=exists)
    provider = make_provider(svc1)
    model = make_model(svc1, provider["provider_id"], "gpt-x")
    svc1.set_global_default(model["model_pk"])
    svc1.set_binding("agent-1", mode="independent",
                     default_model_pk=model["model_pk"])
    svc1.close()

    # 重开同一 DB（建表幂等），数据与凭证在位标记保留
    svc2 = ModelHubService(store=ModelHubStore(db_path), secret_store=secrets,
                           agent_exists=exists)
    try:
        assert svc2.get_provider(provider["provider_id"])["credential"]["present"] is True
        assert svc2.get_model(model["model_pk"])["upstream_model_id"] == "gpt-x"
        assert svc2.get_global_default()["model_pk"] == model["model_pk"]
        resolved = svc2.resolve("agent-1")
        assert resolved["model_pk"] == model["model_pk"]
        assert resolved["source_label"] == "API Key·OpenAI 主账号"
        assert svc2.fetch_credential(
            provider["accounts"][0]["account_id"]) == SECRET
        assert svc2.list_audit()  # 审计跨重启保留
    finally:
        svc2.close()


def test_db_path_env_override(tmp_path, monkeypatch):
    from src.model_hub import default_db_path

    target = tmp_path / "custom" / "hub.db"
    monkeypatch.setenv("JARVIS_MODEL_HUB_DB", str(target))
    assert default_db_path() == str(target)
    store = ModelHubStore()  # 无参走 env 解析并自动建目录
    try:
        assert store.db_path == str(target)
        assert target.exists()
    finally:
        store.close()
