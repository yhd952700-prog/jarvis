"""Cold-start guard: lazy route registration must exist and stay opt-in.

Rehearsal 19053 took 407s+/8min without listening because get_app
synchronously imports/registers 138 routers before uvicorn binds.
JARVIS_LAZY_ROUTES=true registers health first and defers the rest to a
background thread; default (unset) keeps synchronous behaviour.
"""
from pathlib import Path

MAIN = Path(__file__).resolve().parents[1] / "src" / "gateway" / "main.py"


def _src() -> str:
    return MAIN.read_text(encoding="utf-8")


def test_lazy_routes_env_gate_exists():
    assert "JARVIS_LAZY_ROUTES" in _src()


def test_health_registered_before_deferred_routes():
    src = _src()
    assert "routes_loading" in src
    # health include must appear in the lazy branch before thread start
    # (first JARVIS_LAZY_ROUTES hit is the _lazy_routes_enabled helper,
    # not the registration branch -- anchor to the branch itself)
    lazy = src.index("if _lazy_routes:")
    thread = src.index("threading.Thread(", lazy)
    assert "app.include_router(health_router)" in src[lazy:thread]


def test_avatar_attach_not_synchronous_in_get_app():
    src = _src()
    idx = src.index("target=ensure_adapters_attached")
    window = src[max(0, idx - 600):idx]
    assert "Thread" in window or "thread" in window


def test_build_info_log_line_cannot_kill_lifespan():
    # 2026-12-29 rehearsal: sidecar entry missing -> build_info judge
    # raised inside lifespan log line -> Application startup failed.
    # A log line must never kill startup.
    src = _src()
    idx = src.index("_build_info_line()")
    window = src[max(0, idx - 400):idx]
    assert "try:" in window
