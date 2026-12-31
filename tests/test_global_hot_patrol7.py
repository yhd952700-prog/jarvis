"""nats-py single-exit guard, Hughes 2026-12-30 patrol7."""
from src.common.nats_url import nats_url_check


def test_nats_url_check_parses_servers():
    out = nats_url_check(
        "nats://user:secret@host1.example.com:4222,tls://host2.example.com")
    assert out is not None
    assert out["provider"] == "nats-py"
    assert out["server_count"] == 2
    assert out["servers"][0] == {
        "scheme": "nats", "host": "host1.example.com", "port": 4222,
        "tls": False, "has_credentials": True}
    assert out["servers"][1]["port"] == 4222
    assert out["servers"][1]["tls"] is True
    assert "secret" not in repr(out) and "user" not in repr(out)


def test_nats_url_check_rejects_bad_input():
    assert nats_url_check("") is None
    assert nats_url_check("garbage") is None
    assert nats_url_check("http://host:4222") is None
    assert nats_url_check("nats://host:99999") is None
    assert nats_url_check("nats://:4222") is None
    assert nats_url_check("nats://host:4222,,nats://other:4222") is None
    assert nats_url_check("nats://host:4222/path?x=1") is None
    assert nats_url_check("ws://host:8080,nats://host:4222") is None
    assert nats_url_check(None) is None
