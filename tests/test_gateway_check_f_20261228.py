"""gateway-check f: entry bind/display/log-dir/port-probe residual shapes."""
from __future__ import annotations

import pytest

from src.gateway import __main__ as entry


class _EvilStr(str):
    def strip(self, *a):  # noqa: D102
        raise RuntimeError("evil strip")


def test_resolve_bind_rejects_garbage_host_and_shadow_port(monkeypatch):
    for host in ("0.0.0.0\r\nX: y", "127.0.0.1:9999", "agent:0.0.0.0",
                 "０.０.０.０", "*.example.com", "999.1.1.1", "127.1",
                 "sk-liveFAKE1234567890"):
        monkeypatch.setenv("HOST", host)
        monkeypatch.setenv("PORT", "8080")
        with pytest.raises(SystemExit):
            entry.resolve_bind()
    for port in ("８０８０", "8_080", "+8080", "08080", "٨٠٨٠"):
        monkeypatch.setenv("HOST", "127.0.0.1")
        monkeypatch.setenv("PORT", port)
        with pytest.raises(SystemExit):
            entry.resolve_bind()
    monkeypatch.setenv("HOST", "0.0.0.0")
    monkeypatch.setenv("PORT", "8080")
    assert entry.resolve_bind() == ("0.0.0.0", 8080)
    monkeypatch.setenv("HOST", "::1")
    assert entry.resolve_bind() == ("::1", 8080)
    monkeypatch.setenv("HOST", "localhost")
    assert entry.resolve_bind() == ("localhost", 8080)


def test_display_host_never_crashes_or_echoes_garbage():
    assert entry.display_host(_EvilStr("0.0.0.0")) == "127.0.0.1"
    assert entry.display_host(["0.0.0.0"]) == "127.0.0.1"
    assert entry.display_host("０.０.０.０") == "127.0.0.1"
    assert entry.display_host("sk-liveFAKE1234567890") == "127.0.0.1"
    assert entry.display_host("127.0.0.1\r\nX: y") == "127.0.0.1"
    assert entry.display_host("::") == "127.0.0.1"
    assert entry.display_host("::1") == "[::1]"
    assert entry.display_host("192.168.1.20") == "192.168.1.20"


def test_resolve_log_dir_garbage_shapes_fall_back(tmp_path):
    assert entry.resolve_log_dir({"handlers": [1]}) == entry.LOG_DIR
    assert entry.resolve_log_dir(
        {"handlers": {"h": {"filename": ["/tmp/x.log"]}}}) == entry.LOG_DIR
    assert entry.resolve_log_dir(
        {"handlers": {"h": {"filename": "/tmp/a\r\nb/x.log"}}}) == entry.LOG_DIR
    assert entry.resolve_log_dir(
        {"handlers": {"h": {"filename": "sk-liveFAKE1234567890/x.log"}}}
    ) == entry.LOG_DIR
    good = tmp_path / "logs" / "gateway.log"
    assert entry.resolve_log_dir(
        {"handlers": {"h": {"filename": str(good)}}}) == good.parent


def test_port_probe_ipv6_and_garbage_shapes():
    # IPv6 loopback free port must probe bindable (was AF_INET-only False).
    port, occupied = entry.find_available_port("::1", 18099, max_attempts=3)
    assert 18099 <= port <= 18101 and occupied == list(range(18099, port))
    for bad in (0, True, "18099", -1, 65536, 18099.0):
        with pytest.raises(OSError):
            entry.find_available_port("127.0.0.1", bad, max_attempts=3)
    port, _ = entry.find_available_port(
        "127.0.0.1", 18102, max_attempts="3")
    assert port >= 18102
    assert entry._can_bind("sk-liveFAKE1234567890", 18103) is False
    assert entry._can_bind("127.0.0.1", True) is False
