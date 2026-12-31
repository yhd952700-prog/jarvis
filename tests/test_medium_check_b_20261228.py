"""medium-check-b 20261228: Medium residual new shapes fail-closed.

Fake transport only; nothing is really published/uploaded.
"""
import io
import os
import urllib.error

import pytest

from src.integrations.base_adapter import AuthType, IntegrationConfig
import src.integrations.medium_adapter as medium_mod
from src.integrations.medium_adapter import (
    MediumAdapter, MediumPost, MediumUser,
)

SECRET = "sk-" + "a" * 30


def _adapter(base="https://api.medium.com/v1", token="tok"):
    cfg = IntegrationConfig(
        name="m", base_url=base,
        auth_type=AuthType.BEARER_TOKEN, access_token=token)
    return MediumAdapter(cfg)


def _raw(name):
    fn = MediumAdapter.__dict__[name]
    return getattr(fn, "__wrapped__", fn)


class _Resp:
    status = 200

    def __init__(self, body):
        self.body = body

    def read(self, n=-1):
        return self.body[:n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_official_host_lock_and_token_rejudged(monkeypatch):
    for base in ("https://evil.example/v1", "http://api.medium.com/v1",
                 "http://169.254.169.254/latest",
                 "https://api.medium.com.evil.example/v1",
                 "https://api.medium.com/v2",
                 "https://api.medium.com/v1?x=1"):
        with pytest.raises(ValueError):
            _adapter(base)
    assert _adapter("").config.base_url == "https://api.medium.com/v1"
    assert _adapter(
        "https://api.medium.com").config.base_url == \
        "https://api.medium.com/v1"
    calls = []
    monkeypatch.setattr(
        medium_mod, "credential_safe_urlopen",
        lambda req, timeout=None: calls.append(req) or _Resp(
            b'{"data":{"id":"u1","username":"bob"}}'))
    a = _adapter()
    a.config.base_url = "https://evil.example/v1"
    with pytest.raises(Exception):
        a._api_call("me")
    a = _adapter()
    a.config.access_token = "tok\r\nX-Evil: 1"
    with pytest.raises(Exception):
        a._api_call("me")
    with pytest.raises(Exception):
        _raw("upload_image")(a, b"\x89PNG\r\n\x1a\n" + b"\x00" * 8, "image/png")
    assert calls == []


def test_create_get_fake_success_and_wrong_cache_refused():
    a = _adapter()
    a._user = MediumUser(id="u1", username="bob", name="Bob")
    a._api_call = lambda p, **k: {"data": {}}
    with pytest.raises(Exception):
        _raw("create_post")(a, MediumPost(title="t", content="c"))
    with pytest.raises(Exception):
        _raw("create_post_in_publication")(
            a, MediumPost(title="t", content="c"), "pub1")
    with pytest.raises(Exception):
        a.get_post("zz")
    assert list(a._cached_posts) == []
    a._api_call = lambda p, **k: {"data": {"id": "OTHER", "title": "x"}}
    with pytest.raises(Exception):
        a.get_post("p1")
    assert list(a._cached_posts) == []
    a._api_call = lambda p, **k: {"data": {"id": "p1", "title": "real"}}
    assert a.get_post("p1").title == "real"


def test_read_faces_secret_partial_identity_dup_and_prefix():
    a = _adapter()
    for data in ({"username": "bob"}, {"id": "u1"},
                 {"id": "u1", "username": "a/b"},
                 {"id": "u1", "username": "@bob"}):
        a._api_call = lambda p, d=data, **k: {"data": d}
        with pytest.raises(Exception):
            a.get_user_by_username("bob")
    a._api_call = lambda p, **k: {"data": {
        "id": "u1", "username": "bob", "name": SECRET,
        "url": "https://medium.com/@bob?access_token=" + SECRET}}
    user = a.get_user_by_username("bob")
    assert SECRET not in repr(user)
    a._api_call = lambda p, **k: {"data": [
        {"id": "c1", "name": SECRET, "username": "a/b",
         "url": "https://x.example/?token=" + SECRET},
        {"id": "c1", "name": "dup"}]}
    rows = a.list_publication_contributors("pub1")
    assert rows == [{"id": "c1"}]
    a._user = MediumUser(id="u1", username="bob", name="B")
    a._api_call = lambda p, **k: {"data":
                                  [{"junk": 1}] * 10000
                                  + [{"id": "real", "name": "R"},
                                     {"id": "real", "name": "dup"}]}
    pubs = a.list_user_publications()
    assert [p.id for p in pubs] == ["real"]
    pubs.clear()
    assert len(a._publications) == 1
    u = a.get_user()
    u.username = "mallory"
    assert a._user.username == "bob"


def test_write_secret_canonical_and_garbage_post_refused():
    a = _adapter()
    for post in (
            MediumPost(title=SECRET, content="c"),
            MediumPost(title="t", content="password=hunter2secret"),
            MediumPost(title="t", content="c",
                       canonical_url="http://169.254.169.254/x"),
            MediumPost(title="t", content="c",
                       canonical_url="https://example.com/x?access_token="
                       + SECRET),
            MediumPost(title="t", content="c",
                       canonical_url="http://localhost/x")):
        with pytest.raises(ValueError) as ei:
            a._build_post_payload(post)
        assert SECRET not in str(ei.value)
    with pytest.raises(ValueError):
        a._build_post_payload({"title": "t"})
    p = a._parse_post_response(
        {"id": "p1", "title": SECRET, "readingTime": -0.0})
    assert p.title == "" and p.reading_time == 0.0
    assert SECRET not in repr(p.extra)

    class EvilEq:
        def __eq__(self, o):
            return True

        def __hash__(self):
            return 1
    p = a._parse_post_response(
        {"id": "p1", "contentFormat": EvilEq(),
         "publishStatus": EvilEq()})
    assert p.content_format.value == "markdown"
    assert p.publish_status.value == "draft"


def test_transport_strict_json_retry_and_error_no_secret(monkeypatch):
    a = _adapter()
    for body in (b'{"data":{"id":"first","id":"second"}}',
                 b'{"data":{"id":"u1","x":NaN}}',
                 b'{"data":{"id":"u1","x":1e999}}'):
        monkeypatch.setattr(
            medium_mod, "credential_safe_urlopen",
            lambda req, timeout=None, b=body: _Resp(b))
        with pytest.raises(Exception):
            a._api_call("me")
    monkeypatch.setattr(
        medium_mod, "credential_safe_urlopen",
        lambda req, timeout=None: _Resp(
            b'{"data":{"url":"https://cdn.example/a.png",'
            b'"url":"https://evil.example/b.png"}}'))
    with pytest.raises(Exception):
        _raw("upload_image")(a, b"\x89PNG\r\n\x1a\n" + b"\x00" * 8, "image/png")
    with pytest.raises(ValueError):
        _raw("upload_image")(a, b"<svg/>", "image/svg+xml")

    def http_err(code, body, headers=None, reason="R"):
        def f(req, timeout=None):
            raise urllib.error.HTTPError(
                req.full_url, code, reason, headers or {},
                io.BytesIO(body))
        return f
    monkeypatch.setattr(
        medium_mod, "credential_safe_urlopen",
        http_err(429, b"{}", {"Retry-After": "7"}))
    with pytest.raises(Exception) as ei:
        a._api_call("me")
    assert ei.value.retry_after == 7
    monkeypatch.setattr(
        medium_mod, "credential_safe_urlopen",
        http_err(500, ("{\"error\":\"" + SECRET + "\"}").encode(),
                 reason="boom " + SECRET))
    with pytest.raises(Exception) as ei:
        a._api_call("me")
    assert SECRET not in str(ei.value)
    assert SECRET not in repr(getattr(ei.value, "response_body", ""))


def test_upload_file_regular_only_and_repr_tamper(tmp_path):
    a = _adapter()
    with pytest.raises((ValueError, OSError)):
        _raw("upload_image_from_file")(a, str(tmp_path))
    fifo = tmp_path / "x.png"
    os.mkfifo(fifo)
    with pytest.raises((ValueError, OSError)):
        _raw("upload_image_from_file")(a, str(fifo))
    a._status = "bogus"
    assert "MediumAdapter" in repr(a)
