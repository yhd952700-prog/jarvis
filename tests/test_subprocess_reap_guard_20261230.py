"""子进程回收守卫：kill/terminate 后必须限时回收，不挂死、不留僵尸。

A23/A24 给 subprocess.run/call/check_output 封了 timeout，偏偏
Popen 家族三面漏在隔壁：sandbox backend kill 后 communicate()
无 timeout（孙进程占管道即挂死执行面，jcode_tool 同形已修）、
selfupgrade install terminate 后不 wait（僵尸+端口仍占）、
orchestrator _terminate_started kill 后不 wait（僵尸）。
"""
import ast
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _calls(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call)]


def test_no_unbounded_communicate_in_src():
    bad = []
    for path in (ROOT / "src").rglob("*.py"):
        if "dual_engine" in path.parts:
            continue
        for call in _calls(path):
            func = call.func
            if isinstance(func, ast.Attribute) and func.attr == "communicate":
                if not any(k.arg == "timeout" for k in call.keywords):
                    bad.append(f"{path.relative_to(ROOT)}:{call.lineno}")
    assert bad == []


def test_terminate_and_kill_sites_reap():
    install = (ROOT / "src/selfupgrade/install.py").read_text(encoding="utf-8")
    assert "proc.terminate()\n    try:\n        proc.wait(timeout=10)" in install
    assert "proc.kill()\n        try:\n            proc.wait(timeout=5)" in install
    orch = (ROOT / "src/upgrade/orchestrator.py").read_text(encoding="utf-8")
    assert "proc.kill()\n            proc.wait(timeout=5)" in orch


def test_backend_timeout_with_pipe_holding_grandchild_returns():
    from src.plugins.sandbox.backends.subprocess_backend import SubprocessBackend

    import src.plugins.sandbox.backends.subprocess_backend as backend_mod

    backend_mod.validate_backend_execute = (
        lambda *a, **k: (None, k.get("environment"), k.get("volumes"))
    )
    backend = SubprocessBackend()
    code = (
        "import subprocess,sys,time;"
        "subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']);"
        "time.sleep(30)"
    )
    started = time.monotonic()
    result = backend.execute("guard-reap-1", [sys.executable, "-c", code], timeout=1, space_id="guard")
    elapsed = time.monotonic() - started
    assert result.success is False
    assert result.exit_code == -1
    assert elapsed < 25
