"""login-check 20261227 guards: desktop login bridge residual shapes.

Probe-proven: container principal/secret/token str()-repr rode the
event queue and the tray token; evil str subclass hooks crashed the
bridge; oversize fields were silently truncated (a truncated secret
would be saved as if real); non-dict auth payloads / bootstrap
sessions crashed; session bootstrap JS carried extra secret fields
into localStorage and emitted NaN; the fetch hook matched any URL
containing the login path and String()-coerced object credentials.
"""
from __future__ import annotations

import queue
import threading

from src.desktop.app import DesktopApp, _NativeBridge
from src.desktop.native_window import auth_hook_js, session_bootstrap_js


class _FakeApp:
    def __init__(self) -> None:
        self.events: queue.Queue = queue.Queue()


class _EvilStr(str):
    def __str__(self):  # noqa: D105
        raise RuntimeError("secret-leak")

    __repr__ = __str__


def _bare_app() -> DesktopApp:
    app = DesktopApp.__new__(DesktopApp)
    app._auth_lock = threading.Lock()
    app._token = ""
    app._token_expires = 0.0
    app._auto_login = None
    return app


def test_bridge_judges_fields_no_repr_no_truncate() -> None:
    fake = _FakeApp()
    bridge = _NativeBridge(fake)
    bridge.remember_login({"api_key": "SECRET"}, ["SECRET"], {"t": "SECRET"})
    bridge.remember_login(_EvilStr("alice"), "pw", "tok")
    bridge.remember_login("a" * 300, "s" * 2000, "t" * 9000)
    bridge.remember_login("alice\nadmin", "pw", "tok")
    bridge.remember_login("alice", "pw", "tok")
    events = [fake.events.get_nowait() for _ in range(5)]
    for _kind, payload in events[:4]:
        assert payload == {"action": "login", "principal": "",
                           "secret": "", "token": ""}
    assert events[4][1] == {"action": "login", "principal": "alice",
                             "secret": "pw", "token": "tok"}
    assert "SECRET" not in repr(events)


def test_auth_event_and_remember_judge_payload() -> None:
    app = _bare_app()
    app._handle_auth_event(["login"])  # type: ignore[arg-type]
    app._remember_login("x")  # type: ignore[arg-type]
    app._remember_login({"principal": {"api_key": "SECRET"},
                         "secret": ["SECRET"], "token": {"x": "SECRET"}})
    assert app._token == ""
    app._remember_login({"principal": "alice", "secret": "pw",
                         "token": "tok"})
    assert app._token == "tok"


def test_set_token_and_bootstrap_judge_session() -> None:
    app = _bare_app()
    app._set_token({"api_key": "SECRET"}, "inf")  # type: ignore[arg-type]
    assert app._token == "" and app._token_expires == 0.0
    app._set_token("tok", float("inf"))
    assert app._token == "tok" and app._token_expires == 0.0

    class _Svc:
        base_url = "http://127.0.0.1:1"

    class _Auto:
        def __init__(self, sess):
            self.sess = sess

        def supported(self):
            return True

        def bootstrap(self, base):
            return self.sess

        def has_credential(self):
            return False

        def consent(self):
            return None

    app.service = _Svc()  # type: ignore[assignment]
    for sess in ("x", {"token": {"api_key": "SECRET"},
                       "expiresAt": {"x": 1}},
                 {"token": "tok2", "expiresAt": float("inf")}):
        app._auto_login = _Auto(sess)  # type: ignore[assignment]
        app._token = ""
        result = app._bootstrap_auto_login()
        assert "SECRET" not in repr(result)
    assert app._token == "tok2" and app._token_expires == 0.0


def test_session_bootstrap_js_whitelist_only() -> None:
    script = session_bootstrap_js(
        {"token": "tok", "principal": "alice", "displayName": "Alice",
         "scope": "root", "permissions": ["read"], "expiresAt": 123.0,
         "client": "desktop", "isRoot": True, "canRotateRecovery": False,
         "password": "SECRET", "api_key": "SECRET"})
    assert "SECRET" not in script and "password" not in script
    assert "tok" in script and "alice" in script
    for sess in ("x", {"principal": {"api_key": "SECRET"},
                       "token": ["SECRET"]},
                 {"principal": "alice", "expiresAt": float("nan")}):
        out = session_bootstrap_js(sess)  # type: ignore[arg-type]
        assert "SECRET" not in out and "NaN" not in out


def test_auth_hook_exact_path_and_string_fields() -> None:
    script = auth_hook_js()
    # Exact pathname match, never substring (evil host/path smuggling).
    assert "indexOf('/v1/auth/login')" not in script
    assert "indexOf('/v1/auth/logout')" not in script
    assert "pathname" in script
    # Object credentials must not String()-coerce into "[object Object]".
    assert "String(principal)" not in script
    assert "String(secret)" not in script
    assert "typeof principal === 'string'" in script
    assert "signed_out" in script and "remember_login" in script
