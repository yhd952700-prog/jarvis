"""remote-check-b: docs/REMOTE-CHECK-B-20261226.md

Remote surface shapes must be judged before they widen bind/origin/host
trust: garbage shapes never crash, never read as loopback/external by
accident, and never fabricate a remote URL/port/mode.
"""
import json
import os

import pytest


def test_loopback_judgement_shapes():
    from src.common.loopback import is_loopback_host

    for good in ("127.0.0.1", "127.0.0.2", "localhost", "localhost.",
                 "LOCALHOST.", "::1", "[::1]", "::1%lo",
                 "::ffff:127.0.0.1", "127.0.0.1%lo", "127.1",
                 "0x7f000001", "0177.0.0.1"):
        assert is_loopback_host(good) is True, good
    for bad in ("", "0.0.0.0", "::", "*", "192.168.1.1", "example.com",
                "[[::1]]", "127.0.0.1]", "[127.0.0.1]", "localhost..",
                "127.0.0.1%lo evil", "1.2.3.4", "0x08080808",
                ["127.0.0.1"], 2130706433, None, True):
        assert is_loopback_host(bad) is False, bad


def test_remote_value_authority():
    from src.common.remote_value import (
        external_bind,
        ipv4_or_none,
        lan_ipv4_or_none,
        listen_port_or_none,
        probe_timeout,
        remote_mode_or_none,
    )

    assert remote_mode_or_none(" TAILSCALE ") == "tailscale"
    assert remote_mode_or_none("off") == "off"
    for bad in (["tailscale"], True, 1, "tailscale\0", "x" * 100, None):
        assert remote_mode_or_none(bad) is None, bad
    assert listen_port_or_none(8080) == 8080
    assert listen_port_or_none("8080") == 8080
    for bad in (0, -1, 99999, True, 8080.5, "8_080", "+8080", "8080@x",
                [8080], None, "  "):
        assert listen_port_or_none(bad) is None, bad
    assert probe_timeout(5) == 5.0
    assert probe_timeout(10**9) == 30.0
    for bad in (float("nan"), float("inf"), "x", -1, 0, True, None):
        assert probe_timeout(bad) == 5.0, bad
    assert ipv4_or_none("100.64.0.1") == "100.64.0.1"
    for bad in (["1.2.3.4"], 2130706433, "::1", "010.0.0.1", None):
        assert ipv4_or_none(bad) is None, bad
    assert lan_ipv4_or_none("192.168.1.5") == "192.168.1.5"
    assert lan_ipv4_or_none("100.64.0.1") == "100.64.0.1"
    for bad in ("0.0.0.0", "127.0.0.1", "169.254.1.1", "224.0.0.1",
                "255.255.255.255", ["192.168.1.5"], None):
        assert lan_ipv4_or_none(bad) is None, bad
    assert external_bind("0.0.0.0") is True
    assert external_bind("[::]") is True
    assert external_bind("192.168.1.5") is True
    for local in ("", "127.0.0.1", "localhost.", "127.1", None, ["0.0.0.0"]):
        assert external_bind(local) is False, local


def test_remote_access_shapes(tmp_path, monkeypatch):
    from src.gateway import remote_access as ra

    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    # Blank requested host must never pass through as '' (uvicorn '' binds
    # every interface); garbage shapes fail closed to loopback/off.
    assert ra.effective_bind_host("", "off") == "127.0.0.1"
    assert ra.effective_bind_host("  ", "tailscale") == "0.0.0.0"
    assert ra.effective_bind_host(["127.0.0.1"], "tailscale") == "127.0.0.1"
    assert ra.effective_bind_host("127.0.0.1", ["tailscale"]) == "127.0.0.1"
    assert ra.effective_bind_host("localhost.", "tailscale") == "0.0.0.0"
    assert ra.effective_bind_host("192.168.1.5", "tailscale") == "192.168.1.5"
    with pytest.raises(ValueError) as exc:
        ra.persist_remote_mode(["tailscale"])
    assert len(str(exc.value)) < 200
    with pytest.raises(ValueError) as exc:
        ra.persist_remote_mode("x" * 100000)
    assert len(str(exc.value)) < 200
    # Persisted garbage: mode off and source must not claim 'persisted'.
    for payload in ('["tailscale"]', '{"mode": ["tailscale"]}',
                    '{"mode": true}', '{"mode": 1}'):
        (tmp_path / "remote_access.json").write_text(payload)
        assert ra.load_persisted_remote_mode() == ("off", "default"), payload
    (tmp_path / "remote_access.json").write_text('{"mode": "tailscale"}')
    assert ra.load_persisted_remote_mode() == ("tailscale", "persisted")
    # Listen port: env/file garbage never fabricates a remote URL port.
    for raw in ("99999", "-1", "0", "8_080", "abc"):
        monkeypatch.setenv("JARVIS_LISTEN_PORT", raw)
        assert ra._listen_port() is None, raw
    monkeypatch.delenv("JARVIS_LISTEN_PORT")
    for payload in ('{"port": true}', '{"port": 99999}',
                    '{"port": 8080.5}', '{"port": -1}'):
        (tmp_path / "gateway.port").write_text(payload)
        assert ra._listen_port() is None, payload
    (tmp_path / "gateway.port").write_text('{"port": 8080}')
    assert ra._listen_port() == 8080
    # CLI probe timeout garbage must not crash the status surface
    # (which isolated: never run a real tailscale CLI in tests).
    monkeypatch.setattr(ra.shutil, "which", lambda name: None)
    assert ra._tailscale_ip_from_cli(timeout=float("nan")) == []
    assert ra._tailscale_ip_from_cli(timeout="x") == []


def test_main_remote_judgement(monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", "/tmp/remote-check-b-audit.db")
    from src.gateway.main import (
        _is_loopback_address,
        development_loopback_origins,
        external_bind_enabled,
        resolve_listen_port,
        resolve_trusted_hosts,
    )

    assert _is_loopback_address("localhost.") is True
    assert _is_loopback_address("::ffff:127.0.0.1") is True
    assert _is_loopback_address(["127.0.0.1"]) is False
    monkeypatch.setenv("JARVIS_LISTEN_PORT", "8_080")
    monkeypatch.delenv("PORT", raising=False)
    monkeypatch.delenv("JARVIS_API_PORT", raising=False)
    assert resolve_listen_port() is None
    monkeypatch.setenv("JARVIS_LISTEN_PORT", "8080@evil.example")
    origins = development_loopback_origins()
    assert origins and all("evil" not in o and "@" not in o for o in origins)
    monkeypatch.setenv("JARVIS_LISTEN_HOST", "localhost.")
    assert external_bind_enabled() is False
    monkeypatch.setenv("JARVIS_LISTEN_HOST", "[::]")
    assert external_bind_enabled() is True
    # Bare-string allow_origins is one origin, not per-character debris.
    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS", raising=False)
    monkeypatch.delenv("JARVIS_LISTEN_HOST", raising=False)
    monkeypatch.delenv("HOST", raising=False)
    hosts = resolve_trusted_hosts("http://phone.example:8080", True)
    assert "phone.example" in hosts
    hosts = resolve_trusted_hosts([123, None, ["x"]], True)
    assert hosts == ["127.0.0.1", "localhost", "::1"]


def test_host_guard_bare_string_shapes():
    monkeypatch_env = os.environ.setdefault(
        "AUDIT_DB_PATH", "/tmp/remote-check-b-audit.db")
    assert monkeypatch_env
    from src.gateway.main import HostGuardMiddleware

    async def app(scope, receive, send):  # pragma: no cover
        raise AssertionError

    guard = HostGuardMiddleware(
        app, "phone.example", "http://phone.example:8080")
    assert guard.allowed_hosts == {"phone.example"}
    assert guard.allowed_origins == {"http://phone.example:8080"}
    guard = HostGuardMiddleware(app, [123, None, "ok.example"], [123, None])
    assert guard.allowed_hosts == {"ok.example"}
    assert guard.allowed_origins == set()
    json.dumps(sorted(guard.allowed_hosts))
