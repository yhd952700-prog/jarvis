"""stop_installed 双引擎进程面（第二十三批 C）。

钉版 Node sidecar（runtime-node/node.exe + sidecar/src/server.ts）与
Go 引擎（go-engine/bin/jarvis-go-engine.exe）是随包生产进程：网关被
强杀/崩溃后它们成孤儿继续锁 runtime-node/go-engine，覆盖升级清根、
卸载删根、回滚剪枝都会撞锁。此前 stop.py 只认 python 入口与
--vite node（注释还写「生产安装包不带 node」，双引擎入包后已过期），
孤儿在位仍报 stopped=True。匹配须精确：exe 在本安装根对应目录内，
node 还须命令行带 sidecar 入口（用户借随包 node 跑自己的脚本不杀）。
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.desktop.stop import stop_installed  # noqa: E402


class _FakeProc:
    def __init__(self, pid, exe, cmdline):
        self.pid = pid
        self.info = {"pid": pid, "name": Path(exe).name, "exe": exe,
                     "cmdline": cmdline}
        self.alive = True
        self.terminated = False

    def terminate(self):
        self.terminated = True
        self.alive = False

    def kill(self):
        self.alive = False

    def wait(self, timeout=None):
        return 0

    def is_running(self):
        return self.alive

    def status(self):
        return "running" if self.alive else "zombie"


def _run(monkeypatch, tmp_path, procs):
    fake = types.ModuleType("psutil")
    fake.STATUS_ZOMBIE = "zombie"
    fake.CONN_LISTEN = "LISTEN"
    fake.process_iter = lambda attrs=None: iter(procs)
    fake.net_connections = lambda kind=None: []
    monkeypatch.setitem(sys.modules, "psutil", fake)
    return stop_installed(tmp_path, timeout=0.2)


def test_stop_matches_pinned_node_sidecar_and_go_engine(monkeypatch, tmp_path):
    node = _FakeProc(
        41001, str(tmp_path / "runtime-node" / "node.exe"),
        [str(tmp_path / "runtime-node" / "node.exe"),
         str(tmp_path / "sidecar" / "src" / "server.ts")])
    go = _FakeProc(
        41002, str(tmp_path / "go-engine" / "bin" / "jarvis-go-engine.exe"),
        [str(tmp_path / "go-engine" / "bin" / "jarvis-go-engine.exe")])
    result = _run(monkeypatch, tmp_path, [node, go])
    assert node.terminated, result
    assert go.terminated, result
    assert result["stopped"] is True
    assert {m["pid"] for m in result["matched"]} == {41001, 41002}


def test_stop_spares_unrelated_node_and_outside_go(monkeypatch, tmp_path):
    # 借随包 node 跑用户脚本：exe 在根内但命令行无 sidecar 入口，不杀
    user_node = _FakeProc(
        41003, str(tmp_path / "runtime-node" / "node.exe"),
        [str(tmp_path / "runtime-node" / "node.exe"), "C:/work/my-script.js"])
    # 另一份安装/拷贝的 Go 引擎：exe 不在本根，不杀
    outside_go = _FakeProc(
        41004, "C:/OtherJarvis/go-engine/bin/jarvis-go-engine.exe",
        ["C:/OtherJarvis/go-engine/bin/jarvis-go-engine.exe"])
    # 系统 node 跑同名 server.ts：exe 不在随包 runtime-node，不杀
    system_node = _FakeProc(
        41005, "C:/Program Files/nodejs/node.exe",
        ["C:/Program Files/nodejs/node.exe",
         str(tmp_path / "sidecar" / "src" / "server.ts")])
    result = _run(monkeypatch, tmp_path, [user_node, outside_go, system_node])
    assert not user_node.terminated, result
    assert not outside_go.terminated, result
    assert not system_node.terminated, result
    assert result["matched"] == []
