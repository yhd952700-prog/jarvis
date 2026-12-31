"""credential-check 20261227 guards: desktop auto-login residual shapes."""
import json

import pytest

from src.desktop import auto_login as m
from src.desktop.auto_login import AutoLogin, session_from_login

SECRET = "SECRETXYZ"


def test_session_flags_and_containers_judged():
    s = session_from_login({
        "access_token": [SECRET], "principal": {"x": SECRET},
        "display_name": [SECRET], "scope": {"x": SECRET},
        "permissions": [[SECRET], "read", "read", "x" * 300],
        "is_root": "false", "can_rotate_recovery": "false",
    })
    assert SECRET not in json.dumps(s)
    assert s["token"] == "" and s["principal"] == "" and s["scope"] == ""
    assert s["permissions"] == ["read"]
    assert s["isRoot"] is False and s["canRotateRecovery"] is False
    ok = session_from_login({"access_token": "tok", "principal": "alice",
                             "permissions": ["read"], "is_root": 1,
                             "can_rotate_recovery": True})
    assert ok["token"] == "tok" and ok["isRoot"] is True
    assert ok["canRotateRecovery"] is True
    many = session_from_login({"access_token": "t",
                               "permissions": [f"p{i}" for i in range(100000)]})
    assert len(many["permissions"]) <= 256


def test_session_body_shape_judged():
    for bad in (["x"], None, "x", 1):
        s = session_from_login(bad)
        assert s["token"] == "" and s["isRoot"] is False

    class Evil(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)
    s = session_from_login(Evil())
    assert s["token"] == "" and SECRET not in json.dumps(s)


def test_consent_dup_and_huge_fail_closed(tmp_path):
    a = AutoLogin(tmp_path)
    a.consent_path.parent.mkdir(parents=True)
    a.consent_path.write_text('{"consent":"denied","consent":"granted"}')
    assert a.consent() is None
    a.consent_path.write_text('{"consent":"granted"}' + " " * 200000)
    assert a.consent() is None
    a.record_consent(True)
    assert a.consent() == "granted"


def test_consent_tmp_symlink_not_followed(tmp_path):
    a = AutoLogin(tmp_path)
    a.consent_path.parent.mkdir(parents=True)
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL")
    (a.consent_path.parent / "auto-login-consent.tmp").symlink_to(victim)
    a.record_consent(True)
    assert victim.read_text() == "ORIGINAL"
    assert a.consent() == "granted"


def test_save_validates_principal_secret(tmp_path):
    a = AutoLogin(tmp_path)
    a.record_consent(True)
    for principal, secret in (([SECRET], "s"), ("alice", {"x": SECRET}),
                              ("a\nb", "s"), ("alice", "x" * 100000),
                              ("", "s"), ("alice", "")):
        with pytest.raises(ValueError) as ei:
            a.save(principal, secret)
        assert SECRET not in str(ei.value)


def test_load_payload_judged(tmp_path, monkeypatch):
    a = AutoLogin(tmp_path)
    a.credential_path.parent.mkdir(parents=True)
    a.credential_path.write_bytes(b"x")
    cases = [
        b'{"version":[1],"principal":"a","secret":"s"}',
        b'{"version":true,"principal":["SECRETXYZ"],"secret":{"x":1}}',
        b'{"version":"1","principal":"a","secret":"s"}',
        b'{"version":1,"principal":"a\\nb","secret":"s"}',
        b'{"version":1,"principal":"a","secret":"s","sid":["x"]}',
        b'{"version":1,"version":1,"principal":"a","secret":"s"}',
    ]
    for payload in cases:
        monkeypatch.setattr(m, "_crypt", lambda d, protect, p=payload: p)
        assert a.load() is None, payload
    good = b'{"version":1,"principal":"alice","secret":"s3cret","sid":"","extra":"SECRETXYZ"}'
    monkeypatch.setattr(m, "_crypt", lambda d, protect: good)
    loaded = a.load()
    assert loaded["principal"] == "alice" and loaded["secret"] == "s3cret"
    assert SECRET not in json.dumps(loaded)


def test_login_url_and_timeout_judged(tmp_path):
    a = AutoLogin(tmp_path)
    for url in ([SECRET], {"x": SECRET}, "http://127.0.0.1@evil.example/",
                "http://192.168.1.5/", "http://127.0.0.1:99999/",
                "http://127.0.0.1/path?x=1", "ftp://127.0.0.1/"):
        assert a.login(url, "alice", "s") is None
    for timeout in (float("inf"), float("nan"), -1, 0, "5", [5], 10000):
        assert a.login("http://127.0.0.1:9", "alice", "s",
                       timeout=timeout) is None
    with pytest.raises(ValueError) as ei:
        AutoLogin({"x": SECRET})
    assert SECRET not in str(ei.value)
