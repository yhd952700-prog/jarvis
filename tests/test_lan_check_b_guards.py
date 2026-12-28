"""lan-check-b guards (2026-12-27).

LAN residual b: settings/device/token files (duplicate keys,
symlink, unbounded), backend target tamper leaking relay secret
to a LAN host, evil-subclass hooks in pair/guards, tampered
device rows crashing, access-log secret riding. Garbage fails
closed; stock bad rows are cleaned on read, never deleted here.
"""
from __future__ import annotations

import importlib.util
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RELAY_PATH = ROOT / "scripts" / "ops" / "lan_relay.py"
SECRET = "sk-probe-SECRET-1234567890abcdef"


def _load_relay():
    spec = importlib.util.spec_from_file_location(
        "lan_relay_lan_check_b", RELAY_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _state(mod, tmp_path):
    return mod.RelayState(
        backend_host="127.0.0.1", backend_port=8080,
        lan_host="192.168.1.5", lan_port=8090, admin_port=8091,
        devices=mod.DeviceStore(tmp_path / "devices.json"),
        admin_token="admin-token-probe-123456")


class EvilStr(str):
    def strip(self, *a):
        return "123456"

    def lower(self):
        return "bearer " + SECRET

    def startswith(self, *a):
        return True

    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_backend_target_judged_and_tamper_never_leaks(tmp_path, monkeypatch):
    mod = _load_relay()
    with pytest.raises(ValueError):
        mod.RelayState(
            backend_host=EvilStr("192.168.1.99"), backend_port=8080,
            lan_host="192.168.1.5", lan_port=8090, admin_port=8091,
            devices=mod.DeviceStore(tmp_path / "d.json"),
            admin_token="admin-token-probe-123456")
    state = _state(mod, tmp_path)
    seen = {}

    class FakeConn:
        def __init__(self, host, port, timeout=None):
            seen["host"] = host

        def request(self, method, path, body=None, headers=None):
            seen["headers"] = headers

        def getresponse(self):
            class Resp:
                status = 200

                def read(self, n=-1):
                    return b"{}"
            return Resp()

        def close(self):
            pass

    monkeypatch.setattr(mod.http.client, "HTTPConnection", FakeConn)
    monkeypatch.setattr(mod, "_relay_secret", lambda: SECRET)
    state.backend_host = "192.168.1.99"
    state.backend_port = 9999
    assert state._gateway_call("GET", "/v1/x") is None
    assert "host" not in seen  # relay secret never sent to LAN host
    mod._revoke_tokens(state, {"id": "a" * 16, "secret": "s" * 20,
                               "tokens": ["tok-probe-123456"]})
    assert "host" not in seen
    with pytest.raises(OSError):
        mod.RelayHandler._connect(type("H", (), {"relay": state})())


def test_settings_file_strict_bounded_symlink(tmp_path, monkeypatch):
    from src.gateway import lan_access as la

    settings_dir = tmp_path / "settings"
    settings_dir.mkdir()
    (settings_dir / "lan_access.json").write_text(
        '{"enabled":false,"enabled":true,"subnet":"192.168.1.0/24"}',
        encoding="utf-8")
    monkeypatch.setattr(la, "_relay_dir", lambda: settings_dir)
    assert la._load_settings() == {}  # duplicate key never flips enabled
    assert la._judged_settings(
        {"enabled": True, "updated_at": 10 ** 400}) == {"enabled": True}
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL", encoding="utf-8")
    (settings_dir / "lan_access.json").unlink()
    (settings_dir / "lan_access.json").symlink_to(victim)
    assert la._load_settings() == {}
    la._save_settings({"enabled": False})
    assert victim.read_text(encoding="utf-8") == "ORIGINAL"
    assert la._notice_or_none("note " + SECRET) is None


def test_device_store_strict_foreign_bounded_tampered_rows(tmp_path):
    mod = _load_relay()
    path = tmp_path / "devices.json"
    dev = "a" * 16
    path.write_text(
        '{"%s":{"secret":"firstsecret123","name":"x"},'
        '"%s":{"secret":"secondsecret123","name":"y"},'
        '"foreign":{"api_key":"%s","blob":"%s"}}'
        % (dev, dev, SECRET, "x" * 100000), encoding="utf-8")
    store = mod.DeviceStore(path)
    assert store._devices == {}  # duplicate key: whole file untrusted
    assert SECRET not in str(store._foreign_keys)
    store._save()
    assert SECRET not in path.read_text(encoding="utf-8")

    store._devices[dev] = {"id": dev, "secret": SECRET, "name": "x",
                           "ip": "192.168.1.2", "paired_at": 0,
                           "last_seen_at": 10 ** 400, "tokens": "abc"}
    store.touch(dev, "192.168.1.2")  # giant epoch never crashes
    store.remember_token(dev, "tok-probe-123456")
    assert store._devices[dev]["tokens"] == ["tok-probe-123456"]
    store._devices["b" * 16] = "garbage"
    store.remember_token("b" * 16, "tok-probe-123456")
    store.touch("b" * 16, "192.168.1.2")
    assert store.session("b" * 16) is None


def test_token_files_symlink_and_write_private(tmp_path, monkeypatch):
    mod = _load_relay()
    relay_dir = tmp_path / "relay"
    relay_dir.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text(SECRET + "-from-victim", encoding="utf-8")
    (relay_dir / "admin.token").symlink_to(victim)
    monkeypatch.setattr(mod, "_relay_dir", lambda: relay_dir)
    token = mod._admin_token()
    assert token != SECRET + "-from-victim"
    assert victim.read_text(encoding="utf-8") == SECRET + "-from-victim"
    link = tmp_path / "state.json"
    link.symlink_to(victim)
    mod._write_private(link, "NEWSTATE")
    assert victim.read_text(encoding="utf-8") == SECRET + "-from-victim"
    assert link.read_text(encoding="utf-8") == "NEWSTATE"


def test_pair_and_guards_evil_hooks(tmp_path):
    mod = _load_relay()
    state = _state(mod, tmp_path)
    state.pair_code = "123456"
    state.pair_expires_at = time.time() + 300
    assert state.consume_code(EvilStr("000000")) is False
    state.pair_code = EvilStr("123456")
    assert state.pair_snapshot()["pair_code"] == ""

    class EvilSlice(str):
        def __getitem__(self, item):
            return SECRET

    guard = mod.PairGuard()
    guard.register_failure(EvilSlice("1.2.3.4"))
    assert SECRET not in str(list(guard._failures.keys()))
    guard._failures = {"1.2.3.4": "garbage"}
    guard._locked_until = {"1.2.3.4": 10 ** 400}
    guard.register_failure("1.2.3.4")
    assert guard.blocked_for("1.2.3.4") >= 0
    login = mod.LoginGuard()
    login._failures = {"k": [object()]}
    login.register_failure("dev", "1.2.3.4")
    assert login.blocked_for("dev", "1.2.3.4") >= 0


def test_log_access_secret_and_symlink(tmp_path, monkeypatch):
    mod = _load_relay()
    relay_dir = tmp_path / "relay"
    relay_dir.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL", encoding="utf-8")
    (relay_dir / "access.jsonl").symlink_to(victim)
    monkeypatch.setattr(mod, "_relay_dir", lambda: relay_dir)
    mod._log_access({"path": "/x", "api_key": SECRET, "n": float("nan")})
    assert victim.read_text(encoding="utf-8") == "ORIGINAL"
    (relay_dir / "access.jsonl").unlink()
    mod._log_access({"path": "/x?token=" + SECRET, "api_key": SECRET,
                     "method": "GET", "n": float("inf")})
    text = (relay_dir / "access.jsonl").read_text(encoding="utf-8")
    assert SECRET not in text
    assert "Infinity" not in text and "NaN" not in text


def test_shutdown_sockets_and_string_items_bounded():
    mod = _load_relay()

    class EvilSock:
        @property
        def shutdown(self):
            raise RuntimeError(SECRET)

    assert mod._shutdown_sockets([EvilSock()]) == 0
    from src.common.remote_value import string_items
    assert len(string_items(["x"] * 100000)) <= 1000
    assert string_items([EvilStr("a")]) == []
