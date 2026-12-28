"""flag-check-b guards: shadow switch spellings + flag identity.

Probe-proven before fix: ad-hoc env truthy tables read a
recognizable shadow spelling ("true"+ZWSP, fullwidth) as
garbage -- JARVIS_REQUIRE_EXECUTOR_FENCE / JARVIS_SANDBOX_ENFORCE
did not arm, OTEL_SDK_DISABLED still exported, explicit
JARVIS_HTTP_DOCS=false fell through to the dev-env docs-on
branch, and opt-in switches disagreed with env_flag.  Feature
identity kept NFD/NBSP shadow identities, CGJ/VS/noncharacter/
pure-combining names, and space-split secrets.
"""
import unicodedata

from src.common.feature_value import identity

SHADOW_TRUE = ("true\u200b", "\uff54\uff52\uff55\uff45",
               "on\u034f", "yes\ufe0f", "1\u200b")
SHADOW_FALSE = ("false\u200b", "off\u034f", "no\ufe0f")


def test_require_and_disable_switches_read_shadow_true(monkeypatch):
    from src.observability.tracing import _env_endpoint, tracing_status
    from src.plugins.sandbox.assurance import _enforce_default

    for word in SHADOW_TRUE:
        monkeypatch.setenv("JARVIS_SANDBOX_ENFORCE", word)
        assert _enforce_default() is True, repr(word)
        monkeypatch.setenv("OTEL_SDK_DISABLED", word)
        monkeypatch.setenv(
            "OTEL_EXPORTER_OTLP_ENDPOINT", "https://example.com")
        assert _env_endpoint() is None, repr(word)
        assert tracing_status()["sdk_disabled"] is True, repr(word)
    monkeypatch.setenv("JARVIS_SANDBOX_ENFORCE", "false\u200b")
    assert _enforce_default() is False
    monkeypatch.setenv("OTEL_SDK_DISABLED", "false\u200b")
    assert tracing_status()["sdk_disabled"] is False


def test_opt_in_switches_converged_shadow(monkeypatch):
    from src.dual_engine.host_model_stream import model_tools_enabled
    from src.dual_engine.host_tool_execute import tool_execute_enabled
    from src.gateway.recovery_handoff import remote_recovery_enabled
    from src.gateway.skill_draft_auto import auto_enabled
    from src.kernels.execution import simulated_execution_enabled
    from src.providers.llm_base import simulation_opted_in
    from src.upgrade.backups import _allow_new_master_key
    from src.upgrade.startup_guard import allow_downgrade_requested
    from src.workflow.durable import is_enabled

    cases = [
        ("JARVIS_ALLOW_REMOTE_RECOVERY", remote_recovery_enabled),
        ("JARVIS_RESTORE_ALLOW_NEW_KEY", _allow_new_master_key),
        ("JARVIS_DBOS_DURABLE", is_enabled),
        ("JARVIS_SKILL_DRAFT_AUTO_ENABLED", auto_enabled),
        ("JARVIS_ALLOW_SIMULATED_EXECUTION",
         simulated_execution_enabled),
        ("JARVIS_ALLOW_SIMULATED_EXECUTION", simulation_opted_in),
        ("JARVIS_ALLOW_DATA_DOWNGRADE", allow_downgrade_requested),
        ("JARVIS_OPENCLAW_MODEL_TOOLS", model_tools_enabled),
        ("JARVIS_OPENCLAW_TOOL_EXECUTE", tool_execute_enabled),
    ]
    for env, fn in cases:
        for word in SHADOW_TRUE:
            monkeypatch.setenv(env, word)
            assert fn() is True, (env, repr(word))
        for word in SHADOW_FALSE + ("banana\u200b", ""):
            monkeypatch.setenv(env, word)
            assert fn() is False, (env, repr(word))


def test_plugin_auto_start_shadow():
    from src.kernels.plugin import _plugins_auto_start

    assert _plugins_auto_start({"auto_start": "true\u200b"}) is True
    assert _plugins_auto_start({"auto_start": "false\u200b"}) is False
    assert _plugins_auto_start({"auto_start": True}) is True
    assert _plugins_auto_start({}) is True
    assert _plugins_auto_start({"auto_start": "banana"}) is False


def test_feature_identity_shadow_and_secret():
    nfc = unicodedata.normalize("NFC", "caf\u00e9")
    nfd = unicodedata.normalize("NFD", "caf\u00e9")
    assert identity(nfd) == nfc
    assert identity("a\u00a0b") == "a b"
    assert identity("a\u3000b") == "a b"
    for bad in ("a\u034fb", "a\ufe0fb", "a\U000e0041b",
                "a\ufdd0b", "a\ufffeb", "\u0301", "\u200d",
                "a\u2028b", "a\u2029b",
                "sk- abcdefghijklmnopqrstuvwxyz0123456789",
                "sk-\u00a0abcdefghijklmnopqrstuvwxyz0123456789"):
        assert identity(bad) == "", repr(bad)
    # Legit ZWNJ/ZWJ names and plain identities retained.
    assert identity("a\u200cb") == "a\u200cb"
    assert identity("flag-1") == "flag-1"
    assert identity("  space-1  ") == "space-1"
