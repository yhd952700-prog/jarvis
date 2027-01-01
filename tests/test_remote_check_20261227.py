"""remote-check 20261227: docs/REMOTE-CHECK-20261227.md

Residual remote shapes: persisted mode/port files (duplicate keys,
symlinks, unbounded reads), Tailscale probe addresses (only the
CGNAT range is a Tailscale address), evil str subclasses, and
garbage listen hosts must never widen bind/whitelist trust or
fabricate a remote URL.
"""
import os

import pytest


class _Evil(str):
    def strip(self, *a):
        raise RuntimeError("SECRETX hook")

    def lower(self, *a):
        raise RuntimeError("SECRETX hook")


def test_remote_value_exact_types_and_tailscale_range():
    from src.common.loopback import is_loopback_host
    from src.common.remote_value import (
        external_bind,
        ipv4_or_none,
        lan_subnet_or_none,
        remote_mode_or_none,
        string_items,
        tailscale_ipv4_or_none,
    )

    assert remote_mode_or_none(_Evil("tailscale")) is None
    assert ipv4_or_none(_Evil("100.64.0.1")) is None
    assert lan_subnet_or_none(_Evil("192.168.0.0/16")) is None
    assert external_bind(_Evil("0.0.0.0")) is False
    assert is_loopback_host(_Evil("127.0.0.1")) is False
    assert string_items(_Evil("phone.example")) == []
    assert string_items([_Evil("a.example"), "b.example"]) == ["b.example"]
    # Only 100.64.0.0/10 is a Tailscale IPv4 address.
    assert tailscale_ipv4_or_none("100.64.0.1") == "100.64.0.1"
    assert tailscale_ipv4_or_none("100.127.255.254") == "100.127.255.254"
    for bad in ("8.8.8.8", "192.168.1.5", "100.63.0.1", "100.128.0.1",
                "127.0.0.1", _Evil("100.64.0.1"), ["100.64.0.1"], None):
        assert tailscale_ipv4_or_none(bad) is None, bad


def test_listen_host_judgement():
    from src.common.remote_value import listen_host_or_none

    assert listen_host_or_none("127.0.0.1") == "127.0.0.1"
    assert listen_host_or_none(" 0.0.0.0 ") == "0.0.0.0"
    assert listen_host_or_none("[::1]") == "[::1]"
    assert listen_host_or_none("LOCALHOST") == "localhost"
    for bad in ("evil host", "a\nSet-Cookie: x", "host@evil", "a/b",
                "x" * 300, "", "  ", _Evil("127.0.0.1"), ["127.0.0.1"],
                None, True, "host:8080"):
        assert listen_host_or_none(bad) is None, bad


def test_persisted_mode_and_port_files_strict(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_REMOTE_MODE", raising=False)
    monkeypatch.delenv("JARVIS_LISTEN_PORT", raising=False)
    from src.gateway import remote_access as R

    settings = tmp_path / "remote_access.json"
    # Duplicate keys: later value must not flip remote mode on.
    settings.write_text('{"mode":"off","mode":"tailscale"}')
    assert R.load_persisted_remote_mode() == ("off", "default")
    settings.write_text('{"mode":"tailscale","x":NaN}')
    assert R.load_persisted_remote_mode() == ("off", "default")
    # Symlinked settings file is not followed.
    outside = tmp_path / "outside.json"
    outside.write_text('{"mode":"tailscale"}')
    settings.unlink()
    os.symlink(outside, settings)
    assert R.load_persisted_remote_mode() == ("off", "default")
    settings.unlink()
    settings.write_text('{"mode":"tailscale"}')
    assert R.load_persisted_remote_mode() == ("tailscale", "persisted")

    port_file = tmp_path / "gateway.port"
    port_file.write_text('{"port":8080,"port":9999}')
    assert R._listen_port() is None
    port_file.write_text('{"port":8080}' + " " * 200000)
    assert R._listen_port() is None
    outside_port = tmp_path / "outside.port"
    outside_port.write_text('{"port":7777}')
    port_file.unlink()
    os.symlink(outside_port, port_file)
    assert R._listen_port() is None
    port_file.unlink()
    port_file.write_text('{"port":8080}')
    assert R._listen_port() == 8080


@pytest.mark.fake_tailscale_cli
def test_tailscale_probe_only_cgnat(tmp_path, monkeypatch):
    from src.gateway import remote_access as R

    # 真假可执行文件走有界 CLI 探针（tailscale-check 20261227 换缝，
    # 断言不降：公网/局域网行不收、CGNAT 行收、狂喷行不撑爆）。
    fake = tmp_path / "tailscale"
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "print('8.8.8.8')\nprint('192.168.1.5')\nprint('100.100.1.2')\n"
        "for _ in range(5000): print('1.2.3.4')\n")
    fake.chmod(0o755)
    monkeypatch.setattr(R.shutil, "which", lambda _x: str(fake))
    assert R._tailscale_ip_from_cli() == ["100.100.1.2"]

    import scripts.gen_local_cert as glc
    import scripts.start_jarvis as sj

    monkeypatch.setattr(glc.shutil, "which", lambda _x: str(fake))
    assert glc.tailscale_ipv4_addresses() == ["100.100.1.2"]
    monkeypatch.setattr(sj.shutil, "which", lambda _x: str(fake))
    assert sj._tailscale_ipv4() == "100.100.1.2"


def test_status_garbage_listen_host_not_external(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("JARVIS_LISTEN_HOST", "evil host\nSet-Cookie: x")
    monkeypatch.delenv("JARVIS_REMOTE_MODE", raising=False)
    from src.gateway import remote_access as R
    from src.gateway.main import external_bind_enabled, resolve_listen_host

    assert R._listen_host() == "127.0.0.1"
    assert R._external_bind_active() is False
    assert resolve_listen_host() == ""
    assert external_bind_enabled() is False
    monkeypatch.setenv("JARVIS_LISTEN_HOST", "0.0.0.0")
    assert R._external_bind_active() is True
    assert external_bind_enabled() is True


def test_effective_bind_host_evil_subclass():
    from src.gateway.remote_access import effective_bind_host

    assert effective_bind_host(_Evil("127.0.0.1"), "tailscale") == "127.0.0.1"
    assert effective_bind_host("127.0.0.1", _Evil("tailscale")) == "127.0.0.1"
    assert effective_bind_host("127.0.0.1", "tailscale") == "0.0.0.0"
