"""Guards for scripts/true_backend_rehearsal_gates.py.

Rehearsal only: the formal gateway (8080/19052) must never be
the rehearsal target, ambient shadow env must not ride into
the isolated boot, and an incomplete gate list never passes.
No gateway is booted here; the real boot is the script's own
evidence run (reliability-29536739).
"""
from __future__ import annotations

import importlib.util
import os
import socket
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "true_backend_rehearsal_gates",
    ROOT / "scripts" / "true_backend_rehearsal_gates.py")
gates = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gates)


def test_formal_ports_and_non_loopback_refused():
    for port in (8080, 19052):
        assert gates.refuse_reason("127.0.0.1", port)
    assert gates.refuse_reason("0.0.0.0", 19199)
    assert gates.refuse_reason("192.168.1.5", 19199)
    assert gates.refuse_reason("127.0.0.1", 80)
    assert gates.refuse_reason("127.0.0.1", 19199) is None
    assert gates.refuse_reason("localhost", 19199) is None


def test_recipe_env_drops_ambient_shadow(tmp_path):
    ambient = {"PATH": "/usr/bin", "HOME": "/home/x",
               "JARVIS_DEMO_SEED": "1",
               "JARVIS_MOCK_METERING": "1",
               "APP_ENV": "development",
               "DEEPSEEK_API_KEY": "must-not-ride-in"}
    env = gates.recipe_env(ambient, tmp_path, "127.0.0.1", 19199)
    assert "JARVIS_DEMO_SEED" not in env
    assert "JARVIS_MOCK_METERING" not in env
    assert "APP_ENV" not in env
    assert "DEEPSEEK_API_KEY" not in env
    assert env["HOST"] == "127.0.0.1"
    assert env["PORT"] == "19199"
    assert env["JARVIS_PORT_AUTO_SWITCH"] == "off"
    assert env["JARVIS_REMOTE_MODE"] == "off"
    assert env["JARVIS_DATA_DIR"] == str(tmp_path)
    # Strict posture + no declared posture = boot refusal.
    assert env["JARVIS_POSTURE_STRICT"] == "1"
    assert env["JARVIS_ENV"] == "production"


def test_verdict_needs_every_gate_passing():
    assert gates.verdict({}) is False
    assert gates.verdict({"a": {"pass": True}}) is True
    assert gates.verdict(
        {"a": {"pass": True}, "b": {"pass": False}}) is False
    assert gates.verdict({"a": {}}) is False


def test_backup_restore_drill_roundtrip(tmp_path):
    rehearsal = gates._load_rehearsal()
    result = gates.backup_restore_drill(
        rehearsal, tmp_path, "abc1234")
    assert result["pass"] is True, result
    assert result["marker_hash_match"] is True
    assert "NOT_VERIFIED" in result["scope"]


def test_port_occupied_sees_live_listener_only():
    listener = socket.socket()
    listener.setsockopt(
        socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    port = listener.getsockname()[1]
    try:
        assert gates.port_occupied("127.0.0.1", port) is True
    finally:
        listener.close()
    assert gates.port_occupied("127.0.0.1", port) is False


def test_main_refuses_formal_port_exit2(tmp_path, capsys):
    code = gates.main([
        "--repo", str(ROOT), "--port", "19052",
        "--workdir", str(tmp_path)])
    assert code == 2
    out = capsys.readouterr().out
    assert '"switch_performed": false' in out
    assert "formal port" in out


def test_seed_rehearsal_app_env_isolated_and_private(tmp_path):
    seeded = gates.seed_rehearsal_app_env(tmp_path)
    app_env = tmp_path / "config" / "app.env"
    assert app_env.is_file()
    assert os.stat(app_env).st_mode & 0o777 == 0o600
    line = app_env.read_text(encoding="utf-8").strip()
    assert line.startswith("JARVIS_JWT_SECRET=")
    assert len(line.split("=", 1)[1]) >= 32
    assert seeded["JARVIS_JWT_SECRET"] == line.split("=", 1)[1]
    # The recipe env gate-pre judges must stay secret-free:
    # preflight refuses ambient JWT keys for formal cutover.
    env = gates.recipe_env({}, tmp_path, "127.0.0.1", 19199)
    assert "JARVIS_JWT_SECRET" not in env
