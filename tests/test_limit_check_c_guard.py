"""limit-check-c guard: shed/body-limit residual shapes fail closed."""
import asyncio
import threading

from src.gateway.http_limits import BodyLimitMiddleware, JsonBodyGuardMiddleware
from src.gateway.load_shed import LoadShedder, classify


def test_queue_cap_zero_disables_signal_not_permanent_shed():
    s = LoadShedder(max_queue_depth=0, queue_depth_fn=lambda: 0,
                    rss_fn=lambda: 0)
    assert s.evaluate() is None
    assert s.evaluate() is None


def test_tampered_shedder_attrs_fail_closed_no_crash_no_secret():
    s = LoadShedder(enabled=False, max_in_flight=1, rss_fn=lambda: 0)
    s.set_in_flight(5)
    s.enabled = "false"
    assert s.evaluate() is None
    s.enabled = True
    s.max_in_flight = {"api_key": "SECRET"}
    assert s.evaluate() in (None, "in_flight")
    s.last_reason = {"api_key": "SECRET"}
    s.shed_by_reason = {"x": {"api_key": "SECRET"}, "rss": "false"}
    s.max_rss_bytes = {"api_key": "SECRET"}
    st = s.status()
    assert "SECRET" not in repr(st)
    assert st["last_reason"] in (None, "unknown", "in_flight")


def test_classify_prefix_boundary():
    assert classify("/v1/chatroom", "POST") == "passthrough"
    assert classify("/v1/chat", "POST") == "sheddable"
    assert classify("/v1/chat/completions", "POST") == "sheddable"
    assert classify("/v1/diagnostics/bundlex", "GET") == "passthrough"


def test_signal_fn_reentry_no_deadlock():
    s = LoadShedder(max_in_flight=1, rss_fn=lambda: 0)
    s._queue_depth_fn = lambda: (s.set_in_flight(0), 0)[1]
    t = threading.Thread(target=s.evaluate, daemon=True)
    t.start(); t.join(5)
    assert not t.is_alive()


async def _run(mw, scope, body=b"x" * 100):
    sent = []
    async def recv():
        return {"type": "http.request", "body": body, "more_body": False}
    async def send(m):
        sent.append(m)
    await mw(scope, recv, send)
    return sent


async def _app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def test_tampered_body_limit_reads_default_not_crash():
    for bad in ("false", {"api_key": "SECRET"}, -5, None):
        mw = BodyLimitMiddleware(_app, max_body_bytes=10)
        mw.max_body_bytes = bad
        sent = asyncio.run(_run(mw, {
            "type": "http", "method": "POST", "path": "/v1/x",
            "headers": [[b"content-length", b"100"]]}))
        assert sent[0]["status"] in (200, 413)
        assert "SECRET" not in repr(sent)


def test_json_guard_preset_flag_and_nonstandard_json():
    deep = b'{"a":' * 200 + b"1" + b"}" * 200
    scope = {"type": "http", "method": "POST", "path": "/v1/x",
             "headers": [[b"content-type", b"application/json"]],
             "jarvis_json_guard_done": True}
    sent = asyncio.run(_run(JsonBodyGuardMiddleware(_app), scope, deep))
    assert sent[0]["status"] == 422
    for body in (b'{"x":NaN}', b'{"x":Infinity}', b'{"x":1,"x":2}'):
        sent = asyncio.run(_run(JsonBodyGuardMiddleware(_app), {
            "type": "http", "method": "POST", "path": "/v1/x",
            "headers": [[b"content-type", b"application/json"]]}, body))
        assert sent[0]["status"] == 400, body
