"""补丁清零分片2 B14/B15/B23 守卫（2026-12-21）。

B15: Activepieces piece runtime 实跑（runtime 装后不跳过）+
api-client 与 openapi 同步（含 execute 路由）。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_b15_api_client_includes_activepieces_execute():
    client = (ROOT / "frontend/src/generated/api-client.ts").read_text(
        encoding="utf-8")
    assert 'path: "/v1/connect-apps/activepieces/execute"' in client
    assert 'path: "/v1/connect-apps/activepieces/connect"' in client
    assert 'path: "/v1/connect-apps/activepieces/status"' in client


def _env_isolate(monkeypatch, env):
    import src.config_manager as cm
    monkeypatch.setattr(cm, "get", lambda key, default=None: default)
    for k in ("AI_PROVIDER_TYPE", "AI_PROVIDER_MODEL",
              "AI_PROVIDER_KEY", "AI_PROVIDER_NAME"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)


def test_b23_env_is_migration_source_not_runtime_fallback(monkeypatch):
    """env 配置只经一次性迁移进注册表；删记录后 env Key 不复活。"""
    import src.ai.model_config as mc
    from src.ai.providers import (MockProvider, OpenAIProvider,
                                 get_provider, reset_provider)
    _env_isolate(monkeypatch, {
        "AI_PROVIDER_TYPE": "openai", "AI_PROVIDER_MODEL": "gpt-x",
        "AI_PROVIDER_KEY": "sk-env-only"})
    monkeypatch.setenv(mc.MODEL_CONFIG_MIGRATE_ENV, "1")
    reset_provider()
    try:
        p = get_provider()
        assert isinstance(p, OpenAIProvider) and p.model == "gpt-x"
        # 迁移已落注册表（唯一权威），不是运行时直读 env
        rows = mc.get_model_config_store().list_models()
        assert len(rows) == 1 and rows[0]["model"] == "gpt-x"
        mc.get_model_config_store().delete(rows[0]["id"], "test")
        reset_provider()
        # 记录已删 = 用户决定；env Key 不得再被运行时兜底使用
        assert isinstance(get_provider(), MockProvider)
    finally:
        reset_provider()


def test_b23_env_skipped_migration_never_uses_env_key(monkeypatch):
    import src.ai.model_config as mc
    from src.ai.providers import MockProvider, get_provider, reset_provider
    _env_isolate(monkeypatch, {
        "AI_PROVIDER_TYPE": "openai", "AI_PROVIDER_MODEL": "gpt-x",
        "AI_PROVIDER_KEY": "sk-env-only"})
    monkeypatch.setenv(mc.MODEL_CONFIG_MIGRATE_ENV, "0")
    reset_provider()
    try:
        assert isinstance(get_provider(), MockProvider)
    finally:
        reset_provider()


def test_b23_no_env_fallback_parameter_surface():
    import inspect
    from src.ai import model_router, providers
    assert "allow_env_fallback" not in inspect.signature(
        providers.resolve_provider).parameters
    assert "allow_env_fallback" not in inspect.signature(
        model_router.provider_for_task).parameters
    assert not hasattr(providers, "detect_provider_type_from_env")
