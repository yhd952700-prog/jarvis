"""Desktop check 20261227 guards: probe surface fail-closed."""
from __future__ import annotations

import socket

import pytest

from src.desktop import probe

SECRET = "SECRETXYZ"


def test_http_json_garbage_never_raises_no_echo():
    for url in ({"api_key": SECRET}, None, [SECRET], "", "file:///etc/hostname",
                "ftp://127.0.0.1/x", "data:text/plain,hi",
                f"http://user:{SECRET}@127.0.0.1:9/", "http://127.0.0.1:99999/",
                "x" * 3000):
        r = probe.http_json(url, timeout=0.2)
        assert r["ok"] is False and SECRET not in str(r), (url, r)
    for timeout in ("x", float("nan"), float("inf"), -5, True, {"k": SECRET}):
        r = probe.http_json("http://127.0.0.1:9/", timeout=timeout)
        assert r["ok"] is False and SECRET not in str(r), (timeout, r)


def test_port_is_free_garbage_false_no_fake_free():
    for port in (True, "8080", {"k": SECRET}, 8080.5, -1, 99999, 0, None):
        assert probe.port_is_free(port) is False, port
    for host in ({"k": SECRET}, None, "", "256.256.256.256", "a b", "x" * 300):
        assert probe.port_is_free(18099, host) is False, host
    assert probe.port_is_free(18099, "127.0.0.1") in (True, False)


def test_pick_port_garbage_and_overflow():
    for args in (("8080", 100), (18099, True), (18099, -3), (18099, "5"),
                 (0, 5), (99999, 5), (None, 5)):
        with pytest.raises(RuntimeError):
            probe.pick_port(*args)
    # 65535 busy: scan must stop at 65535, not crash on 65536
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("127.0.0.1", 65535))
        sock.listen(1)
        if not probe.port_is_free(65535):
            with pytest.raises(RuntimeError):
                probe.pick_port(65535, 3)
    finally:
        sock.close()


def test_discover_and_owner_garbage():
    assert probe.discover_service("89", timeout=0.05) is None
    assert probe.discover_service([{"k": SECRET}, None, True, 0, 99999],
                                  timeout=0.05) is None
    assert probe.discover_service([9], timeout="x") is None
    assert probe.discover_service({"k": SECRET}) is None
    assert probe.listener_pids({"k": SECRET}) == []
    owner = probe.port_owner([SECRET])
    assert owner["pids"] == [] and SECRET not in owner["description"]
    assert probe._windows_probe_targets(8080, {"k": SECRET})  # no raise
    assert probe._bind_status(("127.0.0.1", 18099), "x") != "free"


def test_lan_addresses_shapes_and_unspecified(monkeypatch):
    def fake(*a, **k):
        return [(2, 1, 6, "", ("0.0.0.0", 0)), (2, 1, 6, "", ("192.168.1.5", 0)),
                (2, 1, 6, "", ("224.0.0.1", 0)), (2, 1, 6, "", ("127.0.0.1", 0)),
                (2, 1, 6, "", ("169.254.1.1", 0))]
    monkeypatch.setattr(probe.socket, "getaddrinfo", fake)
    assert probe.lan_addresses() == ["192.168.1.5"]
    for shapes in ([("x",)], [None], "garbage", None,
                   [(2, 1, 6, "", ({"k": SECRET}, 0))]):
        monkeypatch.setattr(probe.socket, "getaddrinfo",
                            lambda *a, s=shapes, **k: s)
        assert probe.lan_addresses() == [], shapes
