"""health-next11 guards: remote-mode resolve must not import web stack.

Probe 2026-12-29 (isolated 19053, lazy routes, load~9-12):
health 12.67s, ready mark 9.19s, entry-import -> entry-main
segment 1.91s. Inside it, ``from .remote_access import
effective_bind_host, resolve_remote_mode`` (bind decision,
before uvicorn) imported fastapi/pydantic and
``.policy.require_admin_principal`` (kernels enforcement/risk/
sovereignty chain) only because the settings router lives in
the same module. Isolated: remote_access import 0.93s,
policy import 1.08s, fastapi 0.68s. The router is only needed
when routes register (lazy background) or the settings page
calls it; resolving off/tailscale before bind needs neither.
Router/request/endpoint names stay available via PEP 562
module __getattr__ (main.py ``from .remote_access import
router`` and existing tests keep working). Fence/auth core
stay synchronous.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "src/gateway/remote_access.py").read_text(encoding="utf-8")


def test_remote_access_top_level_no_web_stack():
    head = SRC.split("def _build_router", 1)[0]
    assert "from fastapi import" not in head
    assert "from pydantic import" not in head
    assert "from .policy import" not in head
    assert "def __getattr__" in SRC


def test_resolve_remote_mode_imports_no_fastapi_or_policy():
    code = (
        "import sys\n"
        "from src.gateway.remote_access import "
        "effective_bind_host, resolve_remote_mode\n"
        "assert resolve_remote_mode()[0] in ('off', 'tailscale')\n"
        "assert effective_bind_host('127.0.0.1', 'off') == '127.0.0.1'\n"
        "assert 'fastapi' not in sys.modules, 'fastapi imported'\n"
        "assert 'src.gateway.policy' not in sys.modules, 'policy imported'\n"
        "print('ok')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT,
        capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_router_still_builds_lazily_with_admin_gate():
    from src.gateway import remote_access as ra

    router = ra.router
    paths = {getattr(r, "path", "") for r in router.routes}
    assert "/v1/remote-access/status" in paths
    assert "/v1/remote-access/mode" in paths
    assert ra.RemoteModeRequest(mode="off").mode == "off"
    # Admin gate still wired: endpoint dependencies non-empty.
    for route in router.routes:
        assert route.dependencies or route.dependant.dependencies


def test_fence_still_synchronous():
    main = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "attach_default_executor_fence()" in main
    assert "jarvis-lazy-fence" not in main
