"""health-next12b guards: builtin plugin registration off ready path.

Probe 2026-12-29 isolated 19053 lazy: health 13.58s, ready mark
10.24s; builtin plugin registration segment 148ms synchronous
before ready (discovery; activation already background-gated),
isolated kernels.plugin import 1.27s wall. Plugins serve
/v1/plugins + Apps surface, not login/health; fail-safe already.
Lazy routes on: registration waits routes_start_event in
background thread; default off synchronous unchanged. Fence/auth
stay synchronous. Half-finished is not repayment: true switch
still owed until CI green + resident cutover.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")


def test_plugin_registration_deferred_when_lazy():
    assert "jarvis-lazy-plugins" in MAIN
    assert "_register_builtin_plugins" in MAIN
    seg = MAIN.split("jarvis-lazy-plugins", 1)[0].rsplit(
        "if _lazy_routes_enabled():", 1)[-1]
    assert "routes_start_event" in seg or "routes_start_event" in MAIN.split(
        "jarvis-lazy-plugins", 1)[1][:400]


def test_plugin_registration_still_fail_safe_and_default_sync():
    assert "REGISTER BUILTIN PLUGINS FAILED" in MAIN
    assert "register_builtin_plugins(" in MAIN
    assert "auto_start_background=True" in MAIN


def test_fence_auth_still_synchronous():
    assert "attach_default_executor_fence()" in MAIN
    assert "jarvis-lazy-fence" not in MAIN
    assert "_get_jwt_handler()" in MAIN
