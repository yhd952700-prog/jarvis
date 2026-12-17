"""Tailscale 探针隔离回归测试：任何测试都不得执行真实的本机 Tailscale 探测。

背景：2026-12-09 testshard 全量跑期间出现待定权限请求
``connector-attempt-1f81e85e...``（“show this device's Tailscale IP
addresses”），主线决定不批准。根因是三处产品代码会跑 ``tailscale ip``：
``scripts/gen_local_cert.py``（证书 SAN）、
``src/gateway/remote_access.py``（网关对外绑定时的 Host 白名单）、
``scripts/start_jarvis.py``（``--remote-mode tailscale`` 展示行）。
``tests/conftest.py`` 的会话级 fixture 已把三处探针钉死为空；
``tests/test_gen_local_cert.py`` 另用固定假 IP ``100.64.0.1`` 覆盖 SAN 分支。

本文件是绊线：把 ``subprocess.run`` 换成“见 ``tailscale`` 即失败”的记录器，
再走三条可达路径。隔离在位时三条路径都不触碰子进程；一旦有人拆掉隔离，
真实 ``tailscale ip`` 调用会撞上记录器，用例变红——而不是悄悄再向设备要权限。
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts import gen_local_cert as glc


@pytest.fixture
def _no_real_tailscale_subprocess(monkeypatch):
    """任何以 ``tailscale`` 二进制为 argv[0] 的子进程调用都直接失败。"""
    real_run = subprocess.run

    def _guarded_run(*args, **kwargs):
        argv = args[0] if args else kwargs.get("args")
        first = ""
        if isinstance(argv, (list, tuple)) and argv:
            first = str(argv[0])
        elif isinstance(argv, str):
            first = argv
        if first.endswith("tailscale") or "/tailscale" in first:
            raise AssertionError(
                "测试执行了真实的 tailscale 子进程调用：%r（应由 "
                "tests/conftest.py 的 _isolate_tailscale_probe 隔离）" % (argv,)
            )
        return real_run(*args, **kwargs)

    monkeypatch.setattr(subprocess, "run", _guarded_run)


def test_certificate_generation_never_runs_tailscale_cli(
    _no_real_tailscale_subprocess, tmp_path
):
    cert = tmp_path / "c.pem"
    key = tmp_path / "k.key"
    result = glc.generate_certificate(cert, key)
    assert cert.is_file() and key.is_file()
    # 会话级隔离把证书侧探针钉死为空：SAN 里不应出现任何 Tailscale 段地址。
    # （固定假 IP 100.64.0.1 进 SAN 的分支由 tests/test_gen_local_cert.py
    # 的模块级 fixture 另行覆盖。）
    assert not [s for s in result["sans"] if s.startswith("100.64.")]


def test_gateway_lan_origins_never_runs_tailscale_cli(
    _no_real_tailscale_subprocess, monkeypatch
):
    monkeypatch.setenv("JARVIS_LISTEN_HOST", "0.0.0.0")
    from src.gateway.main import lan_write_origins

    origins = lan_write_origins(8137)
    assert all(origin.startswith("http://") for origin in origins)


def test_remote_access_status_never_runs_tailscale_cli(
    _no_real_tailscale_subprocess,
):
    from src.gateway.remote_access import remote_access_status

    status = remote_access_status()
    assert status["tailscale_detected"] is False
    assert status["tailscale_ip"] is None


def test_start_jarvis_lan_urls_never_runs_tailscale_cli(
    _no_real_tailscale_subprocess, monkeypatch, capsys
):
    import scripts.start_jarvis as sj

    monkeypatch.setattr(sj, "_lan_addresses", lambda: ["192.168.1.10"])
    sj._print_lan_urls(
        api_port=8137, host="192.168.1.10", remote_mode="tailscale"
    )
    out = capsys.readouterr().out
    assert "未检测到 Tailscale 地址" in out
