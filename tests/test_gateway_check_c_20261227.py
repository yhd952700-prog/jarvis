"""gateway-check c: main/view-as/license middleware residual shapes."""
import asyncio
import json

import src.licensing.middleware as license_mw
from src.gateway.load_shed import LoadShedder
from src.gateway.main import OverloadGuardMiddleware, _SseAwareGZip
from src.gateway.view_as import ViewAsReadOnlyMiddleware


async def _ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


async def _recv():
    return {"type": "http.request", "body": b""}


def _run(mw, scope):
    sent = []

    async def send(message):
        sent.append(message)

    asyncio.run(mw(scope, _recv, send))
    return sent


def _status(sent):
    return sent[0]["status"] if sent else None


def test_overload_garbage_scope_and_path_pass_through():
    mw = OverloadGuardMiddleware(_ok_app, shedder=LoadShedder(enabled=False))
    assert _status(_run(mw, "garbage")) == 200
    assert _status(_run(mw, {"type": "http", "path": ["/v1/health"],
                              "method": "GET"})) == 200
    assert _status(_run(mw, {"type": "http", "path": {"s": "SECRET"},
                              "method": ["POST"]})) == 200


class _BadShedder:
    retry_after = "SECRET-\u4e2d\u6587"

    def set_in_flight(self, n):
        pass

    def should_shed(self, path, method):
        return (True, {"x": "SECRET"})


class _CrashShedder:
    retry_after = 1

    def set_in_flight(self, n):
        raise RuntimeError("SECRET boom")

    def should_shed(self, path, method):
        return "garbage"


def test_overload_bad_shedder_never_crashes_or_echoes():
    sent = _run(OverloadGuardMiddleware(_ok_app, shedder=_BadShedder()),
                {"type": "http", "path": "/v1/chat", "method": "POST"})
    assert _status(sent) == 503
    assert b"SECRET" not in sent[1]["body"]
    headers = dict(sent[0]["headers"])
    assert headers[b"retry-after"].isdigit()
    sent = _run(OverloadGuardMiddleware(_ok_app, shedder=_CrashShedder()),
                {"type": "http", "path": "/v1/chat", "method": "POST"})
    assert _status(sent) == 200  # shedder crash: cap still guards, no 500


def test_gzip_and_viewas_garbage_scope_pass_through():
    assert _status(_run(_SseAwareGZip(_ok_app), "garbage")) == 200
    assert _status(_run(ViewAsReadOnlyMiddleware(_ok_app), "garbage")) == 200


def test_license_verdict_shapes_fail_closed(monkeypatch):
    monkeypatch.setattr(license_mw, "licensing_enabled", lambda: True)
    scope = {"type": "http", "path": "/v1/chat"}
    for verdict in ("garbage",
                    {"allowed": "false",
                     "status": {"status": "expired", "reason": "x"}},
                    {"allowed": 1, "status": {}},
                    {"allowed": False, "status": "garbage"},
                    {"allowed": False,
                     "status": {"status": {"s": "SECRET"},
                                "reason": {"s": "SECRET"}}}):
        monkeypatch.setattr(license_mw, "enforce", lambda v=verdict: v)
        sent = _run(license_mw.LicenseGateMiddleware(_ok_app), scope)
        assert _status(sent) == 403, verdict
        assert b"SECRET" not in sent[1]["body"]
        detail = json.loads(sent[1]["body"])["detail"]
        assert isinstance(detail["status"], str)
        assert isinstance(detail["message"], str)

    def _boom():
        raise RuntimeError("SECRET boom")

    monkeypatch.setattr(license_mw, "enforce", _boom)
    sent = _run(license_mw.LicenseGateMiddleware(_ok_app), scope)
    assert _status(sent) == 403
    assert b"SECRET" not in sent[1]["body"]
    # Garbage scope passes through; true allow still allows.
    assert _status(_run(license_mw.LicenseGateMiddleware(_ok_app),
                        "garbage")) == 200
    monkeypatch.setattr(license_mw, "enforce",
                        lambda: {"allowed": True, "status": {}})
    assert _status(_run(license_mw.LicenseGateMiddleware(_ok_app),
                        scope)) == 200
