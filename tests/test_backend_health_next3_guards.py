"""health-next3 guards: fail-open non-gate segments must not gate health.

Profile 2026-12-29 (isolated 19053, lazy routes, load~7.5): health
35.5s, ready mark 30.91s. Largest lifespan deltas before yield:
secrets/JWT/RBAC +5.30s (contains integration-registry bootstrap:
27 adapter classes discovered, fail-open, adapters connect on
demand) and executor-fence segment +3.71s (contains legacy
.env model-config migration: fail-open enhancement, never a boot
precondition). Under lazy routes both must run in background
threads after the lifespan-ready event, like legacy-memory/kernels.
Default (lazy off) stays synchronous. Auth core (api keys / JWT /
identity) and the executor fence itself stay synchronous.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")


def test_integration_bootstrap_deferred_under_lazy():
    assert 'name="jarvis-lazy-integrations"' in MAIN
    fn = MAIN.split("def _bootstrap_integrations", 1)[1].split(
        "jarvis-lazy-integrations", 1)[0]
    assert "bootstrap_global_registry" in fn
    seg = MAIN.split("def _deferred_integrations", 1)[1].split(
        "threading.Thread(", 1)[0]
    assert "routes_start_event" in seg
    assert ".wait(" in seg  # timeout fallback, not a hard gate


def test_legacy_model_config_migration_deferred_under_lazy():
    assert 'name="jarvis-lazy-model-config"' in MAIN
    fn = MAIN.split("def _migrate_legacy_model_config", 1)[1].split(
        "jarvis-lazy-model-config", 1)[0]
    assert "migrate_env_config_to_store" in fn
    seg = MAIN.split("def _deferred_model_config", 1)[1].split(
        "threading.Thread(", 1)[0]
    assert "routes_start_event" in seg
    assert ".wait(" in seg


def test_auth_and_fence_stay_synchronous():
    # The deferral must not swallow the auth core or the fence:
    # both still run on the yield path in both modes.
    assert "_get_jwt_handler()" in MAIN
    assert "attach_default_executor_fence()" in MAIN
    assert "jarvis-lazy-jwt" not in MAIN
    assert "jarvis-lazy-fence" not in MAIN
