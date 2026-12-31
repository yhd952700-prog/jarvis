"""tailscale-check 20261227: docs/TAILSCALE-CHECK-20261227.md

Residual Tailscale shapes: interface enumeration (evil containers /
properties, unbounded CGNAT lists into the Host whitelist), CLI
probe output (unbounded capture), garbage explicit bind hosts
passthrough, garbage probe-timeout defaults, and script copies.
"""
import socket
import sys
import types


class _EvilDict(dict):
    def items(self):
        raise RuntimeError("SECRETX hook")


class _EvilList(list):
    def __getitem__(self, key):
        raise RuntimeError("SECRETX hook")


class _EvilAddr:
    @property
    def family(self):
        raise RuntimeError("SECRETX hook")


class _Addr:
    family = socket.AF_INET

    def __init__(self, ip):
        self.address = ip


def _fake_psutil(monkeypatch, ret):
    mod = types.ModuleType("psutil")
    mod.net_if_addrs = lambda: ret
    monkeypatch.setitem(sys.modules, "psutil", mod)


def test_interface_enumeration_evil_and_bounded(monkeypatch):
    from src.gateway import remote_access as ra

    for ret in (_EvilDict(a=[]), {"tailscale0": _EvilList()},
                {"tailscale0": [_EvilAddr()]}, ["not-a-dict"], None):
        _fake_psutil(monkeypatch, ret)
        assert ra._tailscale_ip_from_interfaces() == []
    many = {
        f"if{i}": [_Addr(f"100.{64 + (i * 64 + j) // 65536}."
                          f"{((i * 64 + j) // 256) % 256}.{(i * 64 + j) % 256}")
                    for j in range(64)]
        for i in range(256)
    }
    _fake_psutil(monkeypatch, many)
    found = ra._tailscale_ip_from_interfaces()
    assert 0 < len(found) <= 16
    _fake_psutil(monkeypatch, {"tailscale0": [_Addr("100.64.1.2"),
                                              _Addr("8.8.8.8"),
                                              _Addr("100.64.1.2")]})
    assert ra._tailscale_ip_from_interfaces() == ["100.64.1.2"]


def test_cli_probe_bounded_and_judged(tmp_path):
    from src.common.remote_value import tailscale_cli_addresses

    # A spewing / garbage CLI never yields unbounded capture or a
    # non-CGNAT address; a real CGNAT line still survives.
    assert tailscale_cli_addresses(None) == []
    assert tailscale_cli_addresses(["tailscale"]) == []
    assert tailscale_cli_addresses(123) == []
    spew = tmp_path / "tailscale"
    spew.write_text("#!/usr/bin/env python3\n"
                    "print('100.64.1.2')\nprint('x' * 1000000)\n")
    spew.chmod(0o755)
    assert tailscale_cli_addresses(str(spew)) == []
    good = tmp_path / "tailscale-good"
    good.write_text("#!/usr/bin/env python3\n"
                    "print('8.8.8.8')\nprint('100.64.1.2')\n")
    good.chmod(0o755)
    assert tailscale_cli_addresses(str(good)) == ["100.64.1.2"]


def test_effective_bind_host_garbage_fail_closed():
    from src.gateway.remote_access import effective_bind_host

    for bad in ("evil\nhost", "0.0.0.0:8080", "x" * 300, "host name",
                "a/b", "user@host", "[::1", "127.0.0.1\nFAKE LOG"):
        assert effective_bind_host(bad, "off") == "127.0.0.1", bad
        assert effective_bind_host(bad, "tailscale") == "127.0.0.1", bad
    assert effective_bind_host(" 192.168.1.5 ", "off") == "192.168.1.5"
    assert effective_bind_host("127.0.0.1", "tailscale") == "0.0.0.0"
    assert effective_bind_host("", "tailscale") == "0.0.0.0"
    assert effective_bind_host("", "off") == "127.0.0.1"


def test_probe_timeout_default_judged():
    from src.common.remote_value import probe_timeout

    for bad_default in (float("inf"), -5, "x", None, True, 10 ** 9):
        value = probe_timeout("garbage", default=bad_default)
        assert type(value) is float and 0.1 <= value <= 30.0, bad_default
    assert probe_timeout("garbage", default=2.5) == 2.5


def test_warn_and_endpoint_no_garbage_echo(monkeypatch, capsys):
    from src.gateway import __main__ as entry
    from src.gateway import remote_access as ra

    entry.warn_if_exposed("evil\nFAKE LOG", 8080, ["tailscale"])
    out = capsys.readouterr().out
    assert "FAKE LOG" not in out

    def boom(mode):
        raise OSError("SECRETX /private/path")

    monkeypatch.setattr(ra, "persist_remote_mode", boom)
    try:
        ra.remote_access_set_mode(ra.RemoteModeRequest(mode="off"), "admin")
    except Exception as exc:  # HTTPException
        assert "SECRETX" not in str(getattr(exc, "detail", exc))
    else:  # pragma: no cover
        raise AssertionError("expected HTTPException")
