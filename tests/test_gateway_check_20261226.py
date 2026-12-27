"""gateway-check 续批 b: gateway middleware shapes fail-closed."""
import asyncio
import logging

from src.gateway.http_limits import BodyLimitMiddleware, JsonBodyGuardMiddleware
from src.gateway.load_shed import LoadShedder, classify, shed_response_body
from src.gateway.request_timing import RequestTimingMiddleware


async def _ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


async def _recv():
    return {"type": "http.request", "body": b""}


def _run(coro):
    sent = []

    async def send(message):
        sent.append(message)

    asyncio.run(coro(send))
    return sent


def test_timing_garbage_scope_message_status_no_crash(caplog):
    # Non-dict scope passes through to the app untouched.
    sent = _run(lambda send: RequestTimingMiddleware(_ok_app)([], _recv, send))
    assert sent and sent[0]["status"] == 200

    async def bad_app(scope, receive, send):
        await send({"type": "http.response.start", "status": ["200"],
                    "headers": []})
        await send("hello")

    with caplog.at_level(logging.INFO, logger="src.gateway.request_timing"):
        sent = _run(lambda send: RequestTimingMiddleware(
            bad_app, slow_threshold_s=0)(
            {"type": "http", "method": ["GET"], "path": "/x\r\nFAKE log"},
            _recv, send))
    assert len(sent) == 2
    assert "FAKE" not in caplog.text
    assert "['GET']" not in caplog.text


def test_timing_threshold_garbage_defaults(monkeypatch):
    for garbage in ("abc", float("nan"), float("inf"), -5, True, ["1"]):
        mw = RequestTimingMiddleware(_ok_app, slow_threshold_s=garbage)
        assert mw.slow_threshold_s == 2.0
    assert RequestTimingMiddleware(
        _ok_app, slow_threshold_s=0).slow_threshold_s == 0.0
    for env in ("nan", "inf", "-3", "1e999", "abc"):
        monkeypatch.setenv("JARVIS_SLOW_REQUEST_S", env)
        assert RequestTimingMiddleware(_ok_app).slow_threshold_s == 2.0
    monkeypatch.setenv("JARVIS_SLOW_REQUEST_S", "0.5")
    assert RequestTimingMiddleware(_ok_app).slow_threshold_s == 0.5


def test_body_limit_prefixes_bare_string_and_garbage():
    mw = BodyLimitMiddleware(_ok_app, max_body_bytes=10,
                             max_upload_bytes=999,
                             upload_prefixes="/v1/files")
    assert mw.upload_prefixes == ("/v1/files",)
    assert mw._limit_for({"type": "http", "path": "/x", "headers": []}) == 10
    assert mw._limit_for(
        {"type": "http", "path": "/v1/files/a", "headers": []}) == 999
    mw2 = BodyLimitMiddleware(
        _ok_app, upload_prefixes=[123, None, ["x"], "/v1/files", "/v1/files"])
    assert mw2.upload_prefixes == ("/v1/files",)
    mw3 = BodyLimitMiddleware(_ok_app, upload_prefixes=[123, None])
    assert "/v1/files" in mw3.upload_prefixes  # garbage -> shipped default
    # Garbage path/scope never crash the limit judgement.
    assert mw._limit_for({"type": "http", "path": ["/x"], "headers": []}) == 10
    sent = _run(lambda send: mw([], _recv, send))
    assert sent and sent[0]["status"] == 200


def test_body_limit_message_shapes_fail_closed():
    mw = BodyLimitMiddleware(_ok_app, max_body_bytes=10)
    scope = {"type": "http", "path": "/x", "headers": []}

    async def recv_bad():
        return "hello"

    sent = _run(lambda send: mw(scope, recv_bad, send))
    assert sent  # app still answers; middleware did not crash

    async def recv_str_body():
        return {"type": "http.request", "body": "x" * 50}

    sent = _run(lambda send: mw(scope, recv_str_body, send))
    assert sent[0]["status"] == 413  # str body counted, not waved through

    async def recv_container_body():
        return {"type": "http.request", "body": ["SECRET"]}

    sent = _run(lambda send: mw(scope, recv_container_body, send))
    assert sent[0]["status"] == 413
    assert b"SECRET" not in sent[-1].get("body", b"")


def test_json_guard_garbage_scope_and_frames():
    sent = _run(lambda send: JsonBodyGuardMiddleware(_ok_app)([], _recv, send))
    assert sent and sent[0]["status"] == 200
    scope = {"type": "http", "method": "POST", "path": "/x",
             "headers": [(b"content-type", b"application/json")]}

    async def recv_bad():
        return "hello"

    sent = _run(lambda send: JsonBodyGuardMiddleware(_ok_app)(
        scope, recv_bad, send))
    assert sent


def test_load_shed_classify_garbage():
    assert classify(["/v1/health"], "GET") == "passthrough"
    assert classify(123, "GET") == "passthrough"
    assert classify(b"/v1/chat", "GET") == "passthrough"
    assert classify("/v1/approvals/x", ["POST"]) == "passthrough"
    assert classify("/v1/chat", 123) == "sheddable"
    assert classify("/v1/health", "GET") == "critical"
    assert classify("/v1/approvals/x", "post") == "critical"


def test_load_shedder_constructor_and_signals_garbage():
    assert LoadShedder(enabled="false").enabled is False
    assert LoadShedder(enabled=True).enabled is True
    shedder = LoadShedder(max_in_flight="abc", max_queue_depth=float("nan"),
                          retry_after=True, recover_factor=float("nan"))
    assert shedder.max_in_flight == 150
    assert shedder.max_queue_depth == 4
    assert shedder.retry_after == 5
    assert shedder.recover_factor == 0.8
    shedder = LoadShedder(queue_depth_fn=123, rss_fn="x")
    assert shedder.queue_depth() is None
    assert shedder.rss_bytes() >= 0
    shedder = LoadShedder(max_in_flight=1,
                          queue_depth_fn=lambda: float("nan"),
                          rss_fn=lambda: float("inf"))
    assert shedder.queue_depth() is None
    assert shedder.rss_bytes() == 0
    shedder.set_in_flight(3)
    shedder.set_in_flight(float("nan"))  # garbage keeps last true count
    assert shedder.in_flight == 3


def test_shed_response_body_garbage_bounded():
    body = shed_response_body(["SECRET"], "abc", None)
    assert body["reason"] == "load_shed:unknown"
    assert body["retry_after"] == 5
    assert "SECRET" not in str(body)
    body = shed_response_body("x\r\nFAKE", 5, 10)
    assert "\r" not in body["reason"] and "FAKE" not in body["reason"]
    assert shed_response_body("rss", 5, 10)["reason"] == "load_shed:rss"
