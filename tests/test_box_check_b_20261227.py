"""box-check-b 20261227 守卫：Box 适配器残留面判定。

登记 docs/BOX-CHECK-B-20261227.md。离线 mock urlopen，
不发真请求；探针只临时目录先实证、先红后修。首批与
drive-check-b 已判定面不重做。
"""
from unittest.mock import patch

import pytest

import src.integrations.box_adapter as box_mod
from src.common.box_value import box_datetime_or_raise, box_url_value
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.box_adapter import BoxAdapter, BoxTask

SECRET = "sk-" + "A" * 40


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(base_url="", **cfg):
    config = IntegrationConfig(
        name="box", base_url=base_url,
        auth_type=AuthType.BEARER_TOKEN,
        access_token=cfg.pop("access_token", "tok123"), **cfg)
    ad = BoxAdapter(config)
    ad.set_central_approval_gate(_Gate())
    return ad


class _Resp:
    status = 200

    def __init__(self, body):
        self.body = body
        self.read_args = []

    def read(self, n=-1):
        self.read_args.append(n)
        return self.body if n < 0 else self.body[:n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def _fake(body, cap):
    def fake(req, timeout=None):
        cap.append((req.full_url, dict(req.headers)))
        return _Resp(body)
    return fake


def test_official_hosts_pinned_and_token_judged():
    with pytest.raises(ValueError):
        _adapter("https://evil.example/2.0")
    ad = _adapter("https://api.box.com")
    assert ad.config.base_url == "https://api.box.com/2.0"
    cap = []
    ad.config.base_url = "https://evil.example/2.0"
    ad._upload_url = "https://evil.example"
    with patch.object(box_mod, "credential_safe_urlopen",
                      _fake(b'{"id":"1","name":"x"}', cap)):
        with pytest.raises(Exception):
            ad.get_current_user()
    assert cap == []
    ad.config.base_url = "https://api.box.com/2.0"
    cap.clear()
    with patch.object(
            box_mod, "credential_safe_urlopen",
            _fake(b'{"entries":[{"id":"9","name":"f"}]}', cap)):
        ad.upload_file("0", "f.txt", b"hi")
    assert cap[0][0].startswith("https://upload.box.com/api/2.0/")
    for tok in (["x"], "tok\r\nX-Evil: 1"):
        ad = _adapter(api_key="validkey123")
        ad.config.access_token = tok
        cap.clear()
        with patch.object(
                box_mod, "credential_safe_urlopen",
                _fake(b'{"entries":[{"id":"9","name":"f"}]}', cap)):
            with pytest.raises(Exception):
                ad.upload_file("0", "f.txt", b"hi")
        assert cap == []


def test_strict_bounded_responses():
    ad = _adapter()
    cap = []
    with patch.object(
            box_mod, "credential_safe_urlopen",
            _fake(b'{"id":"1","id":"2","name":"x"}', cap)):
        with pytest.raises(Exception):
            ad.get_current_user()
    with patch.object(
            box_mod, "credential_safe_urlopen",
            _fake(b'{"id":"1","space_amount":NaN}', cap)):
        with pytest.raises(Exception):
            ad.get_current_user()
    resp = _Resp(b'{"id":"1","name":"x"}')

    def fake(req, timeout=None):
        cap.append(req.full_url)
        return resp

    with patch.object(box_mod, "credential_safe_urlopen", fake):
        assert ad.get_current_user().id == "1"
    assert resp.read_args and all(
        isinstance(n, int) and n > 0 for n in resp.read_args)
    cap.clear()
    with patch.object(
            box_mod, "credential_safe_urlopen",
            _fake(b'{"entries":[{"id":"9","id":"10"}]}', cap)):
        with pytest.raises(Exception):
            ad.upload_file("0", "f.txt", b"hi")
    resp = _Resp(b"x" * 10)
    with patch.object(box_mod, "credential_safe_urlopen",
                      lambda req, timeout=None: resp):
        assert ad.download_file("1") == b"x" * 10
    assert resp.read_args and all(
        isinstance(n, int) and n > 0 for n in resp.read_args)


def test_link_url_and_expiry_shapes():
    assert box_url_value("https://app.box.com/s/abc") != ""
    assert box_url_value("https://dl.boxcloud.com/x") != ""
    for bad in ("http://localhost:8080/s/x",
                "https://evil.example/s/x",
                "https://app.box.com/s/x#" + SECRET,
                "https://app.box.com/s/x?access_token=" + SECRET,
                "https://app.box.com.evil.example/s/x"):
        assert box_url_value(bad) == "", bad
    for bad in ("2000-01-01T00:00:00Z", "2999-01-01T00:00:00"):
        with pytest.raises(ValueError):
            box_datetime_or_raise(bad, "unshared_at")
    assert box_datetime_or_raise(
        "2999-01-01T00:00:00Z", "unshared_at")


def test_status_evil_shapes_and_upload_name():
    ad = _adapter()
    ad._user_name = SECRET
    ad._cached_files = "abc"
    status = ad.get_status()
    assert SECRET not in str(status.extra)
    assert status.extra["cached_files"] == 0

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)

    parsed = ad._parse_file(EvilDict(id="1"))
    assert parsed.id == "" and SECRET not in str(parsed)

    class EvilEq(str):
        def __eq__(self, other):
            return True

        __hash__ = str.__hash__

    task = BoxTask(action=EvilEq("banana"), rule=EvilEq("banana"))
    assert task.action == "review" and type(task.action) is str
    assert task.rule == "all_assignees" and type(task.rule) is str
    cap = []
    for name in ("../evil.txt", SECRET + ".txt", "a\u202eb.txt"):
        with patch.object(
                box_mod, "credential_safe_urlopen",
                _fake(b'{"entries":[{"id":"9"}]}', cap)):
            with pytest.raises(Exception):
                ad.upload_file("0", name, b"hi")
    assert cap == []
