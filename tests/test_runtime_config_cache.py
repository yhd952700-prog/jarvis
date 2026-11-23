"""R2 cold-start fix #7: load_runtime_config is cached per process.

The gateway entry point (``__main__.resolve_timeout_options``) and
``get_app()`` both need the runtime config; before this fix each call
re-read and re-parsed the YAML files. The cache must reuse the loaded
config while its inputs are unchanged, and must reload when an input
(env var or config file) actually changes.
"""

from src.gateway import main as gateway_main


def test_repeated_calls_reuse_cached_config(monkeypatch):
    calls = []
    real = gateway_main._load_runtime_config_uncached

    def counting():
        calls.append(1)
        return real()

    monkeypatch.setattr(gateway_main, "_load_runtime_config_uncached", counting)
    gateway_main._RUNTIME_CONFIG_CACHE = None
    gateway_main._RUNTIME_CONFIG_CACHE_KEY = None

    first = gateway_main.load_runtime_config()
    second = gateway_main.load_runtime_config()
    assert first is second
    assert len(calls) == 1


def test_env_change_invalidates_cache(monkeypatch):
    gateway_main._RUNTIME_CONFIG_CACHE = None
    gateway_main._RUNTIME_CONFIG_CACHE_KEY = None
    first = gateway_main.load_runtime_config()
    monkeypatch.setenv("APP_ENV", "production")
    reloaded = gateway_main.load_runtime_config()
    assert reloaded is not first
    assert reloaded["environment"] == "production"
