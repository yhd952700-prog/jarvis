"""SSE screen-frame shape guard (sse-check 2026-12-27).

Tampered service frames must never stream: false-string available,
container media/sha/reason echoing secrets, non-bytes/huge data,
non-dict first frame crashing, exception text riding the
unavailable frame. Garbage fails closed honestly (409 / unavailable
frame with type name only); a real frame still streams with a
recomputed sha256.
"""
import hashlib

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.desktop_control import build_router

SECRET = "sk-SECRET123456"
PNG = b"\x89PNG\r\n\x1a\nfake-but-bytes"


class _Svc:
    def __init__(self, frame):
        self.frame = frame

    def screen_frame(self, session_id):
        if isinstance(self.frame, Exception):
            raise self.frame
        return self.frame


def _client(frame):
    app = FastAPI()
    app.include_router(build_router(service=_Svc(frame)))
    return TestClient(app, raise_server_exceptions=False)


def _stream(frame):
    return _client(frame).get(
        "/v1/desktop-control/sessions/s1/screen/stream",
        params={"max_frames": 1, "interval_ms": 200})


def test_non_dict_and_false_string_available_never_stream():
    for frame in (["x"], "x", None,
                  {"available": "false", "media_type": "image/png",
                   "data": PNG, "sha256": "abc", "reason": "no"},
                  {"available": 1, "media_type": "image/png",
                   "data": PNG, "sha256": "abc"}):
        r = _stream(frame)
        assert r.status_code == 409, (frame, r.status_code, r.text)
        assert "event: frame" not in r.text


def test_container_reason_media_sha_never_echo_secret():
    r = _stream({"available": False, "reason": {"api_key": SECRET}})
    assert r.status_code == 409 and SECRET not in r.text
    for frame in (
            {"available": True, "media_type": {"api_key": SECRET},
             "data": PNG, "sha256": "abc"},
            {"available": True, "media_type": "text/html\r\nX: 1",
             "data": PNG, "sha256": "abc"},
            {"available": True, "media_type": "image/png",
             "data": "notbytes", "sha256": "abc"},
            {"available": True, "media_type": "image/png",
             "data": b"", "sha256": "abc"}):
        r = _stream(frame)
        assert r.status_code == 409, (frame, r.text)
        assert SECRET not in r.text and "event: frame" not in r.text
    # container sha: frame may stream only with recomputed sha
    r = _stream({"available": True, "media_type": "image/png",
                 "data": PNG, "sha256": {"api_key": SECRET}})
    assert SECRET not in r.text
    if r.status_code == 200:
        assert hashlib.sha256(PNG).hexdigest() in r.text


def test_huge_frame_never_streams():
    r = _stream({"available": True, "media_type": "image/png",
                 "data": b"x" * (17 * 1024 * 1024), "sha256": "abc"})
    assert r.status_code == 409
    assert len(r.text) < 1000


def test_real_frame_streams_with_true_sha():
    r = _stream({"available": True, "media_type": "image/png",
                 "data": PNG, "sha256": "forged"})
    assert r.status_code == 200, r.text
    assert "event: frame" in r.text
    assert hashlib.sha256(PNG).hexdigest() in r.text
    assert "forged" not in r.text


def test_mid_stream_failure_reason_is_type_only():
    calls = {"n": 0}

    class Flaky:
        def screen_frame(self, session_id):
            calls["n"] += 1
            if calls["n"] == 1:
                return {"available": True, "media_type": "image/png",
                        "data": PNG, "sha256": "abc"}
            raise RuntimeError("boom " + SECRET)

    app = FastAPI()
    app.include_router(build_router(service=Flaky()))
    r = TestClient(app, raise_server_exceptions=False).get(
        "/v1/desktop-control/sessions/s1/screen/stream",
        params={"max_frames": 2, "interval_ms": 200})
    assert r.status_code == 200
    assert SECRET not in r.text
    assert "event: unavailable" in r.text


def test_single_screen_same_judgement():
    c = _client({"available": "false", "media_type": "image/png",
                 "data": PNG, "sha256": "abc",
                 "reason": {"api_key": SECRET}})
    r = c.get("/v1/desktop-control/sessions/s1/screen")
    assert r.status_code == 409 and SECRET not in r.text
    c = _client({"available": True, "media_type": "image/png",
                 "data": PNG, "sha256": {"api_key": SECRET}})
    r = c.get("/v1/desktop-control/sessions/s1/screen")
    assert r.status_code == 200 and r.content == PNG
    assert r.headers["x-jarvis-frame-sha256"] == \
        hashlib.sha256(PNG).hexdigest()
