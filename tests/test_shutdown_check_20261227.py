"""Shutdown-check guards (2026-12-27): residual shutdown shapes fail closed."""
import logging
import math
import threading

import pytest


def test_plugin_stop_garbage_timeout_and_thread():
    import src.kernels.plugin as plugin

    saved = plugin._auto_start_thread
    try:
        plugin._auto_start_thread = {"secret": 1}
        assert plugin.stop_plugin_auto_start(timeout={"x": 1}) is False
        ev = threading.Event()
        t = threading.Thread(target=lambda: ev.wait(30), daemon=True)
        t.start()
        plugin._auto_start_thread = t
        # garbage timeout falls back to a bounded default, never crashes/hangs;
        # use a tiny judged timeout to prove alive thread reports False
        assert plugin.stop_plugin_auto_start(timeout=0.05) is False
        ev.set(); t.join(2)
        plugin._auto_start_thread = t
        assert plugin.stop_plugin_auto_start(timeout="5") is True
        assert plugin.stop_plugin_auto_start(timeout=math.inf) is True
    finally:
        plugin._auto_start_thread = saved


def test_network_bus_shutdown_garbage_adapters_no_secret_log(caplog):
    from src.kernels.network import NetworkBus, ProtocolType

    for adapters in ([1, 2], "garbage", None):
        bus = NetworkBus.__new__(NetworkBus)
        bus._adapters = adapters
        bus.shutdown()

    class Bad:
        def close(self):
            raise RuntimeError("secret-token-xyz")

    closed = []
    class Good:
        def close(self):
            closed.append(1)

    bus = NetworkBus.__new__(NetworkBus)
    bus._adapters = {list(ProtocolType)[0]: Bad(), "junk-key": Good(),
                     123: {"secret": 1}}
    with caplog.at_level(logging.WARNING):
        bus.shutdown()
    assert closed == [1]
    assert "secret-token-xyz" not in caplog.text


def test_runner_build_config_judged_host_port_app():
    from src.desktop._runner import build_config

    cfg = build_config("127.0.0.1", 8765)
    assert cfg.host == "127.0.0.1" and cfg.port == 8765
    for host, port in [({"h": 1}, 8000), ("", 8000), ("127.0.0.1", True),
                       ("127.0.0.1", 99999), ("127.0.0.1", "8000"),
                       ("127.0.0.1", 0), ("a b", 8000)]:
        with pytest.raises(ValueError):
            build_config(host, port)
    with pytest.raises(ValueError):
        build_config("127.0.0.1", 8000, log_config={"x": 1})
    with pytest.raises(ValueError):
        build_config("127.0.0.1", 8000, app={"x": 1})


def test_runner_watch_stdin_garbage_server_and_lines(monkeypatch):
    import io
    import src.desktop._runner as runner

    class Server:
        should_exit = False

    server = Server()
    monkeypatch.setattr(runner.sys, "stdin", io.StringIO("hello\nSHUTDOWN\n"))
    runner._watch_stdin(server)
    assert server.should_exit is True
    # garbage server handle must not crash the watch thread
    monkeypatch.setattr(runner.sys, "stdin", io.StringIO("shutdown\n"))
    runner._watch_stdin({"secret": 1})
    monkeypatch.setattr(runner.sys, "stdin", io.StringIO(""))
    runner._watch_stdin(None)


def test_lifecycle_shutdown_actually_closes_and_garbage_not_fake():
    from src.core.lifecycle import LifecycleManager

    closed = []
    class Repo:
        def close(self):
            closed.append(1)
    class App:
        repository = Repo()

    lm = LifecycleManager.__new__(LifecycleManager)
    lm.application = App()
    assert lm.shutdown()["status"] == "stopped"
    assert closed == [1]

    lm = LifecycleManager.__new__(LifecycleManager)
    lm.application = {"secret": 1}
    assert lm.shutdown()["status"] != "stopped"

    class BadRepo:
        def close(self):
            raise RuntimeError("secret-token-xyz")
    class BadApp:
        repository = BadRepo()
    lm = LifecycleManager.__new__(LifecycleManager)
    lm.application = BadApp()
    result = lm.shutdown()
    assert result["status"] != "stopped"
    assert "secret" not in str(result)


def test_browser_close_all_garbage_sessions_do_not_block():
    import src.ai.tools.browser_tools as bt

    closed = []
    class Good:
        def close(self):
            closed.append(1)
    class Bad:
        def close(self):
            raise RuntimeError("secret-token-xyz")

    saved = dict(bt._bot_sessions)
    try:
        bt._bot_sessions.clear()
        bt._bot_sessions.update(
            {"a": Bad(), "b": Good(), "c": {"secret": 1}, "d": "junk"})
        bt.close_all_bot_sessions()
        assert closed == [1]
        assert bt._bot_sessions == {}
        bt._bot_sessions["x"] = {"secret": 1}
        assert bt.close_bot_session("x") is False
        assert "x" not in bt._bot_sessions
    finally:
        bt._bot_sessions.clear()
        bt._bot_sessions.update(saved)
