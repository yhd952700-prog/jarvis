"""gateway-check-e: console_static residual shapes fail-closed."""
import asyncio

import pytest
from fastapi import FastAPI
from starlette.exceptions import HTTPException as SHE

from src.gateway import console_static as cs

SECRET = "SECRET-VALUE"


class Evil(str):
    def __str__(self):
        raise RuntimeError(SECRET)
    __hash__ = str.__hash__


def _mounted(tmp_path):
    (tmp_path / "index.html").write_text(
        "<html><head></head><body>shell</body></html>", encoding="utf-8")
    app = FastAPI()
    assert cs.mount_console(app, tmp_path)
    return app


class _Req:
    def __init__(self, app, scope):
        self.app = app
        self.scope = scope
        self.headers = {}


def _fallback(app, scope):
    return asyncio.run(app.state.console_fallback(_Req(app, scope), SHE(404)))


def test_path_shapes_judged():
    assert cs._is_reserved({"api_key": SECRET}) is True  # garbage: never shell
    assert cs._is_reserved(Evil("/v1/x")) is True
    assert cs._is_reserved("/V1/x") is True
    assert cs._is_reserved("/API/x") is True
    assert cs._is_reserved("/dashboard") is False
    assert cs._looks_like_asset({"a": 1}) is False
    assert cs._looks_like_asset("/foo.js?v=1") is True
    assert cs.cache_control_for({"a": 1}) == "no-store"  # garbage: safest
    assert cs.cache_control_for("/INDEX.HTML") == "no-store"
    assert cs._accepts_gzip({"a": 1}) is False
    assert cs._accepts_gzip(Evil("gzip")) is False
    assert cs._accepts_gzip("gzip;q=0.5") is True
    assert cs._if_none_match_matches(Evil('"x"'), '"x"') is False
    assert cs._if_none_match_matches('"x"', '"x"') is True


def test_resolve_ui2_dir_garbage_rejected(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("x", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert cs.resolve_ui2_dir("") is None  # empty must not serve cwd
    assert cs.resolve_ui2_dir(123) is None
    assert cs.resolve_ui2_dir({"a": 1}) is None
    assert cs.resolve_ui2_dir(b"/tmp") is None
    assert cs.resolve_ui2_dir(tmp_path) == tmp_path
    assert cs.resolve_ui2_dir(str(tmp_path)) == tmp_path


def test_fallback_garbage_never_shell(tmp_path):
    app = _mounted(tmp_path)
    assert _fallback(app, {"path": {"api_key": SECRET},
                           "method": "GET"}) is None
    assert _fallback(app, "garbage") is None
    assert _fallback(app, {"path": "/V1/nope", "method": "GET"}) is None
    resp = _fallback(app, {"path": "/foo.js?v=1", "method": "GET"})
    assert resp is not None and resp.status_code == 404
    resp = _fallback(app, {"path": "/" + "A" * 5000 + ".js",
                           "method": "GET"})
    assert resp.status_code == 404
    assert len(resp.body) < 600  # bounded echo, no 5k path ride-along
    resp = _fallback(app, {"path": "/dashboard", "method": "GET"})
    assert resp is not None and resp.status_code == 200


def test_static_and_shell_garbage_shapes(tmp_path):
    _mounted(tmp_path)
    st = cs._Ui2StaticFiles(directory=str(tmp_path), html=True)
    with pytest.raises(SHE):
        asyncio.run(st.get_response({"api_key": SECRET},
                                    {"method": "GET", "headers": []}))
    with pytest.raises(SHE):
        asyncio.run(st.get_response("index.html", "garbage"))

    class EvilHeaders:
        def get(self, key):
            raise RuntimeError(SECRET)

    class ContainerHeaders:
        def get(self, key):
            return {"api_key": SECRET}

    shell = tmp_path / "index.html"
    assert cs._shell_response(EvilHeaders(), shell, root=True).status_code == 200
    assert cs._shell_response(ContainerHeaders(), shell,
                              root=True).status_code == 200
    with pytest.raises((TypeError, ValueError)) as exc:
        cs._shell_entry({"a": 1})
    assert SECRET not in str(exc.value)
    bad = tmp_path / "bad.html"
    bad.write_bytes(b"\xff\xfe<html>")
    with pytest.raises((TypeError, ValueError, OSError)):
        cs._shell_entry(bad)


def test_state_shapes_never_crash(tmp_path):
    class EvilState:
        @property
        def console_fallback(self):
            raise RuntimeError(SECRET)

    app = FastAPI()
    app.state = EvilState()
    assert cs.is_installed(app) is False
    assert cs.is_installed({"x": 1}) is False

    req = _Req(app, {})
    app2 = FastAPI()
    app2.state.first_screen_served = 123
    req.app = app2
    cs._mark_first_screen(req)  # garbage event: no crash
    with pytest.raises(TypeError):
        cs.mount_console({"x": 1})
    assert cs.mount_console(FastAPI(), 123) is None
